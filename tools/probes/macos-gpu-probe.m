// SPDX-License-Identifier: MIT (Ryzentosh control plane)
// RB-0010 macOS GPU API probe: Metal (families, features, MSL versions, mesh/RT pipeline builds, MetalFX,
// Metal 4 presence), VideoToolbox (hardware decode/encode per codec), OpenGL (CGL), OpenCL and display
// (refresh range, EDR headroom).
//
// Read-only: creates in-process GPU objects and frees them; no identity output (no registryID, no UUIDs,
// no serials, no display serials). The probe writes no files itself, but Metal may fill its per-user
// shader cache and an abort leaves a crash report. Built and run by tools/probes/macos-gpu-probe.sh,
// which runs each area in its own process under a watchdog.
// Status: built -Wall clean on the bench (25G241), but the bench had 0 Metal devices, so the Metal
// paths (mesh/RT MSL, dispatch, Metal 4 factories) have not executed yet.
//
//   clang -fobjc-arc -O1 -Wno-deprecated-declarations macos-gpu-probe.m -o macos-gpu-probe \
//     -framework Foundation -framework Metal -framework VideoToolbox -framework CoreMedia \
//     -framework CoreVideo -framework OpenGL -framework OpenCL -framework AppKit
//   ./macos-gpu-probe --metal | --vt | --gl | --cl | --display   # one area
//   ./macos-gpu-probe --metal4   # Metal 4 object creation only (may abort on non-Metal-4 GPUs)
//   ./macos-gpu-probe            # metal, vt, gl, cl, display in one process (prefer the script)
//

#import <Foundation/Foundation.h>
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#import <VideoToolbox/VideoToolbox.h>
#import <CoreMedia/CoreMedia.h>
#import <CoreVideo/CoreVideo.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/gl3.h>
#import <OpenCL/opencl.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <string.h>

static void out(NSString *fmt, ...) NS_FORMAT_FUNCTION(1, 2);
static void out(NSString *fmt, ...) {
    va_list ap; va_start(ap, fmt);
    NSString *s = [[NSString alloc] initWithFormat:fmt arguments:ap];
    va_end(ap);
    fputs(s.UTF8String, stdout); fputc('\n', stdout); fflush(stdout);
}

static void fourcc(uint32_t c, char b[5]) {
    b[0] = (char)(c >> 24); b[1] = (char)(c >> 16); b[2] = (char)(c >> 8); b[3] = (char)c; b[4] = 0;
}

// BOOL / NSUInteger getters through the runtime, so the probe builds with older SDKs and
// reports "n/a" for selectors the running OS does not have.
static NSString *boolProp(id obj, const char *name) {
    SEL s = sel_registerName(name);
    if (![obj respondsToSelector:s]) return @"n/a";
    return ((BOOL (*)(id, SEL))objc_msgSend)(obj, s) ? @"yes" : @"no";
}
static NSString *uintProp(id obj, const char *name) {
    SEL s = sel_registerName(name);
    if (![obj respondsToSelector:s]) return @"n/a";
    return [NSString stringWithFormat:@"%lu", (unsigned long)((NSUInteger (*)(id, SEL))objc_msgSend)(obj, s)];
}

static const struct { long v; const char *n; } kFamilies[] = {
    {1001, "Apple1"}, {1002, "Apple2"}, {1003, "Apple3"}, {1004, "Apple4"}, {1005, "Apple5"},
    {1006, "Apple6"}, {1007, "Apple7"}, {1008, "Apple8"}, {1009, "Apple9"}, {1010, "Apple10"},
    {2001, "Mac1"}, {2002, "Mac2"}, {3001, "Common1"}, {3002, "Common2"}, {3003, "Common3"},
    {4001, "MacCatalyst1"}, {4002, "MacCatalyst2"}, {5001, "Metal3"}, {5002, "Metal4"}, {5003, "(5003)"},
};

static const struct { unsigned long v; const char *n; } kLangs[] = {
    {(2UL << 16) | 0, "2.0"}, {(2UL << 16) | 4, "2.4"}, {(3UL << 16) | 0, "3.0"}, {(3UL << 16) | 1, "3.1"},
    {(3UL << 16) | 2, "3.2"}, {(4UL << 16) | 0, "4.0"},
};

static NSString *const kComputeSrc =
    @"#include <metal_stdlib>\nusing namespace metal;\n"
     "kernel void add1(device uint *a [[buffer(0)]], uint i [[thread_position_in_grid]]) { a[i] = a[i] + i + 1; }\n";

static NSString *const kMeshSrc =
    @"#include <metal_stdlib>\nusing namespace metal;\n"
     "struct V { float4 p [[position]]; };\n"
     "using M = metal::mesh<V, void, 3, 1, topology::triangle>;\n"
     "[[mesh]] void msh(M m) { V v; v.p = float4(0); m.set_vertex(0, v); m.set_vertex(1, v); m.set_vertex(2, v);\n"
     "  m.set_index(0, 0); m.set_index(1, 1); m.set_index(2, 2); m.set_primitive_count(1); }\n"
     "fragment float4 frag() { return float4(1); }\n";

static NSString *const kRTSrc =
    @"#include <metal_stdlib>\n#include <metal_raytracing>\nusing namespace metal; using namespace raytracing;\n"
     "kernel void rt(primitive_acceleration_structure as [[buffer(0)]], device float *o [[buffer(1)]],\n"
     "               uint i [[thread_position_in_grid]]) {\n"
     "  ray r(float3(0), float3(0, 0, 1)); intersector<triangle_data> x;\n"
     "  auto h = x.intersect(r, as); o[i] = h.distance; }\n";

static void probeMetalDevice(id<MTLDevice> d, NSUInteger idx) {
    out(@"metal.device[%lu].name: %@", (unsigned long)idx, d.name);
    out(@"  location: %@ locationNumber: %@ lowPower: %@ headless: %@ removable: %@ unifiedMemory: %@",
        uintProp(d, "location"), uintProp(d, "locationNumber"), boolProp(d, "isLowPower"),
        boolProp(d, "isHeadless"), boolProp(d, "isRemovable"), boolProp(d, "hasUnifiedMemory"));
    out(@"  architecture: %@", [d respondsToSelector:@selector(architecture)] ? d.architecture.name : @"n/a");
    out(@"  recommendedMaxWorkingSetSize: %@ maxBufferLength: %@ maxThreadgroupMemoryLength: %@",
        uintProp(d, "recommendedMaxWorkingSetSize"), uintProp(d, "maxBufferLength"),
        uintProp(d, "maxThreadgroupMemoryLength"));
    MTLSize t = d.maxThreadsPerThreadgroup;
    out(@"  maxThreadsPerThreadgroup: %lux%lux%lu", (unsigned long)t.width, (unsigned long)t.height, (unsigned long)t.depth);
    out(@"  argumentBuffersSupport(tier): %@ readWriteTextureSupport(tier): %@ maxArgumentBufferSamplerCount: %@",
        uintProp(d, "argumentBuffersSupport"), uintProp(d, "readWriteTextureSupport"),
        uintProp(d, "maxArgumentBufferSamplerCount"));
    const char *bools[] = {
        "supportsRaytracing", "supportsRaytracingFromRender", "supportsPrimitiveMotionBlur",
        "supportsFunctionPointers", "supportsFunctionPointersFromRender", "supportsDynamicLibraries",
        "supportsRenderDynamicLibraries", "supports32BitFloatFiltering", "supports32BitMSAA",
        "supportsBCTextureCompression", "supportsPullModelInterpolation", "supportsShaderBarycentricCoordinates",
        "supportsQueryTextureLOD", "areRasterOrderGroupsSupported", "areProgrammableSamplePositionsSupported",
        "isDepth24Stencil8PixelFormatSupported", "supportsPlacementSparse",
        "supportsMeshShaders" /* private; the AMD driver's flag that §9.2 relies on */};
    for (size_t i = 0; i < sizeof bools / sizeof *bools; i++) out(@"  %s: %@", bools[i], boolProp(d, bools[i]));
    out(@"  sparseTileSizeInBytes: %@", uintProp(d, "sparseTileSizeInBytes"));
    NSMutableArray *fams = [NSMutableArray array];
    for (size_t i = 0; i < sizeof kFamilies / sizeof *kFamilies; i++)
        if ([d supportsFamily:(MTLGPUFamily)kFamilies[i].v]) [fams addObject:@(kFamilies[i].n)];
    out(@"  supportsFamily: %@", [fams componentsJoinedByString:@" "]);
    NSUInteger maxSamples = 0;
    for (NSUInteger s = 1; s <= 8; s *= 2) { if (![d supportsTextureSampleCount:s]) break; maxSamples = s; }
    out(@"  maxTextureSampleCount (of 1/2/4/8): %lu", (unsigned long)maxSamples);

    // MSL language versions the device compiler accepts.
    NSMutableArray *langs = [NSMutableArray array];
    for (size_t i = 0; i < sizeof kLangs / sizeof *kLangs; i++) {
        MTLCompileOptions *o = [MTLCompileOptions new];
        o.languageVersion = (MTLLanguageVersion)kLangs[i].v;
        NSError *e = nil;
        id<MTLLibrary> l = [d newLibraryWithSource:kComputeSrc options:o error:&e];
        [langs addObject:[NSString stringWithFormat:@"%s=%@", kLangs[i].n, l ? @"ok" : @"fail"]];
    }
    out(@"  mslCompile: %@", [langs componentsJoinedByString:@" "]);

    // End-to-end compute: compile, dispatch, verify.
    NSError *e = nil;
    id<MTLLibrary> lib = [d newLibraryWithSource:kComputeSrc options:nil error:&e];
    id<MTLComputePipelineState> ps = lib ? [d newComputePipelineStateWithFunction:[lib newFunctionWithName:@"add1"] error:&e] : nil;
    if (ps) {
        const NSUInteger n = 1024;
        id<MTLBuffer> b = [d newBufferWithLength:n * 4 options:MTLResourceStorageModeShared];
        memset(b.contents, 0, n * 4);
        id<MTLCommandQueue> q = [d newCommandQueue];
        id<MTLCommandBuffer> cb = [q commandBuffer];
        id<MTLComputeCommandEncoder> ce = [cb computeCommandEncoder];
        [ce setComputePipelineState:ps]; [ce setBuffer:b offset:0 atIndex:0];
        [ce dispatchThreads:MTLSizeMake(n, 1, 1) threadsPerThreadgroup:MTLSizeMake(64, 1, 1)];
        [ce endEncoding]; [cb commit]; [cb waitUntilCompleted];
        uint32_t *p = b.contents; BOOL good = YES;
        for (NSUInteger i = 0; i < n; i++) if (p[i] != i + 1) { good = NO; break; }
        out(@"  computeDispatch: %@ (status %ld%@)", good ? @"ok" : @"WRONG RESULT", (long)cb.status,
            cb.error ? [@" " stringByAppendingString:cb.error.localizedDescription] : @"");
    } else out(@"  computeDispatch: FAIL %@", e.localizedDescription);

    // Mesh pipeline build (Metal 3 mesh shaders).
    Class meshDesc = NSClassFromString(@"MTLMeshRenderPipelineDescriptor");
    e = nil;
    id<MTLLibrary> ml = [d newLibraryWithSource:kMeshSrc options:nil error:&e];
    if (!ml) out(@"  meshPipeline: library FAIL %@", e.localizedDescription);
    else if (!meshDesc) out(@"  meshPipeline: n/a (no MTLMeshRenderPipelineDescriptor)");
    else {
        MTLMeshRenderPipelineDescriptor *md = [meshDesc new];
        md.meshFunction = [ml newFunctionWithName:@"msh"];
        md.fragmentFunction = [ml newFunctionWithName:@"frag"];
        md.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
        id mp = [d newRenderPipelineStateWithMeshDescriptor:md options:MTLPipelineOptionNone reflection:nil error:&e];
        out(@"  meshPipeline: %@", mp ? @"ok" : [@"FAIL " stringByAppendingString:e.localizedDescription ?: @"?"]);
    }

    // Ray-tracing pipeline build (intersector in a compute kernel).
    e = nil;
    id<MTLLibrary> rl = [d newLibraryWithSource:kRTSrc options:nil error:&e];
    id rp = rl ? [d newComputePipelineStateWithFunction:[rl newFunctionWithName:@"rt"] error:&e] : nil;
    out(@"  rtPipeline: %@", rp ? @"ok" : [@"FAIL " stringByAppendingString:e.localizedDescription ?: @"?"]);

    // MetalFX availability for this device (framework loaded dynamically).
    [[NSBundle bundleWithPath:@"/System/Library/Frameworks/MetalFX.framework"] load];
    const char *fx[] = {"MTLFXSpatialScalerDescriptor", "MTLFXTemporalScalerDescriptor",
                        "MTLFXTemporalDenoisedScalerDescriptor", "MTLFXFrameInterpolatorDescriptor"};
    for (size_t i = 0; i < sizeof fx / sizeof *fx; i++) {
        Class c = objc_getClass(fx[i]);
        SEL s = sel_registerName("supportsDevice:");
        NSString *r = !c ? @"class absent"
                     : ![c respondsToSelector:s] ? @"no supportsDevice:"
                     : (((BOOL (*)(id, SEL, id))objc_msgSend)(c, s, d) ? @"yes" : @"no");
        out(@"  metalfx.%s.supportsDevice: %@", fx[i], r);
    }

    // Metal 4 surface (presence only; creation is in --metal4).
    const char *m4sel[] = {"newMTL4CommandQueue", "newCommandAllocator", "newCompilerWithDescriptor:error:",
                           "newArgumentTableWithDescriptor:error:"};
    for (size_t i = 0; i < sizeof m4sel / sizeof *m4sel; i++)
        out(@"  metal4.respondsTo.%s: %@", m4sel[i], [d respondsToSelector:sel_registerName(m4sel[i])] ? @"yes" : @"no");
}

static void probeMetal4(void) {
    const char *classes[] = {"MTL4CommandQueueDescriptor", "MTL4CompilerDescriptor", "MTL4ArgumentTableDescriptor",
                             "MTL4CommandAllocatorDescriptor", "MTL4RenderPassDescriptor"};
    for (size_t i = 0; i < sizeof classes / sizeof *classes; i++)
        out(@"metal4.class.%s: %@", classes[i], objc_getClass(classes[i]) ? @"present" : @"absent");
    NSArray<id<MTLDevice>> *devs = MTLCopyAllDevices();
    for (NSUInteger i = 0; i < devs.count; i++) {
        id<MTLDevice> d = devs[i];
        out(@"metal4.device[%lu]: %@ supportsFamily(Metal4=5002): %@", (unsigned long)i, d.name,
            [d supportsFamily:(MTLGPUFamily)5002] ? @"yes" : @"no");
        SEL q = sel_registerName("newMTL4CommandQueue");
        if ([d respondsToSelector:q]) {
            id r = nil;
            @try { r = ((id (*)(id, SEL))objc_msgSend)(d, q); }
            @catch (NSException *x) { out(@"  newMTL4CommandQueue: exception %@", x.reason); continue; }
            out(@"  newMTL4CommandQueue: %@", r ? NSStringFromClass([r class]) : @"nil");
        }
        SEL a = sel_registerName("newCommandAllocator");
        if ([d respondsToSelector:a]) {
            id r = nil;
            @try { r = ((id (*)(id, SEL))objc_msgSend)(d, a); }
            @catch (NSException *x) { out(@"  newCommandAllocator: exception %@", x.reason); continue; }
            out(@"  newCommandAllocator: %@", r ? NSStringFromClass([r class]) : @"nil");
        }
    }
}

static void probeVideoToolbox(void) {
    // VP9 and AV1 are supplemental decoders: they report "no" until registered.
    if (@available(macOS 11.0, *)) {
        VTRegisterSupplementalVideoDecoderIfAvailable('vp09');
        VTRegisterSupplementalVideoDecoderIfAvailable('av01');
        out(@"vt.supplementalDecoders: registered vp09 av01 (if available)");
    }
    const uint32_t dec[] = {'avc1', 'hvc1', 'vp09', 'av01', 'apcn', 'ap4h', 'aprn', 'mp4v', 'mp2v', 'jpeg'};
    for (size_t i = 0; i < sizeof dec / sizeof *dec; i++) {
        char b[5]; fourcc(dec[i], b);
        out(@"vt.hwDecode.%s: %@", b, VTIsHardwareDecodeSupported(dec[i]) ? @"yes" : @"no");
    }
    CFArrayRef list = NULL;
    if (VTCopyVideoEncoderList(NULL, &list) == noErr && list) {
        for (NSDictionary *e in (__bridge NSArray *)list) {
            uint32_t ct = [e[(__bridge NSString *)kVTVideoEncoderList_CodecType] unsignedIntValue];
            char b[5]; fourcc(ct, b);
            id hw = e[(__bridge NSString *)kVTVideoEncoderList_IsHardwareAccelerated];
            out(@"vt.encoder: %s %@ hw=%@", b, e[(__bridge NSString *)kVTVideoEncoderList_EncoderID],
                hw ? ([hw boolValue] ? @"yes" : @"no") : @"unset");
        }
        CFRelease(list);
    }
    // Hardware-required encode sessions: 1280x720, 3 frames; hvc1 also as HEVC Main10 from a 10-bit buffer.
    const uint32_t enc[] = {'avc1', 'hvc1', 'av01', 'apcn', 'hvc1'};
    for (size_t i = 0; i < sizeof enc / sizeof *enc; i++) {
        const BOOL ten = (i == 4);
        char b[16]; fourcc(enc[i], b);
        if (ten) strcpy(b, "hvc1-main10");
        NSDictionary *spec = @{(__bridge NSString *)kVTVideoEncoderSpecification_RequireHardwareAcceleratedVideoEncoder: @YES};
        VTCompressionSessionRef s = NULL;
        OSStatus st = VTCompressionSessionCreate(NULL, 1280, 720, enc[i], (__bridge CFDictionaryRef)spec, NULL, NULL,
                                                 NULL, NULL, &s);
        if (st != noErr || !s) { out(@"vt.hwEncodeSession.%s: create status %d", b, (int)st); continue; }
        if (ten) {
            OSStatus ps = VTSessionSetProperty(s, kVTCompressionPropertyKey_ProfileLevel, kVTProfileLevel_HEVC_Main10_AutoLevel);
            out(@"vt.hwEncodeSession.%s: set Main10 profile status %d", b, (int)ps);
        }
        CVPixelBufferRef pb = NULL;
        CVPixelBufferCreate(NULL, 1280, 720, ten ? kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange
                                                 : kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange,
                            (__bridge CFDictionaryRef)@{(__bridge NSString *)kCVPixelBufferIOSurfacePropertiesKey: @{}}, &pb);
        __block int frames = 0; OSStatus last = noErr;
        for (int f = 0; f < 3 && pb; f++) {
            last = VTCompressionSessionEncodeFrameWithOutputHandler(s, pb, CMTimeMake(f, 30), kCMTimeInvalid, NULL, NULL,
                ^(OSStatus status, VTEncodeInfoFlags flags, CMSampleBufferRef sb) { (void)flags; if (status == noErr && sb) frames++; });
            if (last != noErr) break;
        }
        VTCompressionSessionCompleteFrames(s, kCMTimeInvalid);
        out(@"vt.hwEncodeSession.%s: created, encode status %d, frames out %d", b, (int)last, frames);
        if (pb) CVPixelBufferRelease(pb);
        VTCompressionSessionInvalidate(s); CFRelease(s);
    }
}

static void probeOpenGL(void) {
    CGLRendererInfoObj ri = NULL; GLint nr = 0;
    if (CGLQueryRendererInfo(0xFFFFFFFF, &ri, &nr) == kCGLNoError) {
        for (GLint i = 0; i < nr; i++) {
            GLint id_ = 0, acc = 0, online = 0, vram = 0, glv = 0;
            CGLDescribeRenderer(ri, i, kCGLRPRendererID, &id_);
            CGLDescribeRenderer(ri, i, kCGLRPAccelerated, &acc);
            CGLDescribeRenderer(ri, i, kCGLRPOnline, &online);
            CGLDescribeRenderer(ri, i, kCGLRPVideoMemoryMegabytes, &vram);
            CGLDescribeRenderer(ri, i, kCGLRPMajorGLVersion, &glv);
            out(@"gl.renderer[%d]: id 0x%08x accelerated %d online %d vramMB %d majorGL %d", i, id_, acc, online, vram, glv);
        }
        CGLDestroyRendererInfo(ri);
    }
    struct { const char *n; CGLOpenGLProfile p; } profiles[] = {
        {"4.1core", kCGLOGLPVersion_GL4_Core}, {"legacy", kCGLOGLPVersion_Legacy}};
    for (size_t i = 0; i < 2; i++) {
        CGLPixelFormatAttribute attrs[] = {kCGLPFAAccelerated, kCGLPFANoRecovery, kCGLPFAAllowOfflineRenderers,
                                           kCGLPFAOpenGLProfile, (CGLPixelFormatAttribute)profiles[i].p, 0};
        CGLPixelFormatObj pf = NULL; GLint n = 0; CGLContextObj ctx = NULL;
        if (CGLChoosePixelFormat(attrs, &pf, &n) != kCGLNoError || !pf) { out(@"gl.%s: no accelerated pixel format", profiles[i].n); continue; }
        CGLCreateContext(pf, NULL, &ctx); CGLDestroyPixelFormat(pf);
        if (!ctx) { out(@"gl.%s: context FAIL", profiles[i].n); continue; }
        CGLSetCurrentContext(ctx);
        out(@"gl.%s: vendor=%s renderer=%s version=%s glsl=%s", profiles[i].n,
            (const char *)glGetString(GL_VENDOR), (const char *)glGetString(GL_RENDERER),
            (const char *)glGetString(GL_VERSION), (const char *)glGetString(GL_SHADING_LANGUAGE_VERSION));
        CGLSetCurrentContext(NULL); CGLDestroyContext(ctx);
    }
}

static void probeOpenCL(void) {
    cl_platform_id plats[4]; cl_uint np = 0;
    if (clGetPlatformIDs(4, plats, &np) != CL_SUCCESS || np == 0) { out(@"cl: no platform"); return; }
    if (np > 4) np = 4; // np is the number available, not the number written
    for (cl_uint p = 0; p < np; p++) {
        char buf[512] = {0};
        clGetPlatformInfo(plats[p], CL_PLATFORM_VERSION, sizeof buf, buf, NULL);
        out(@"cl.platform[%u].version: %s", p, buf);
        cl_device_id devs[8]; cl_uint nd = 0;
        if (clGetDeviceIDs(plats[p], CL_DEVICE_TYPE_ALL, 8, devs, &nd) != CL_SUCCESS) continue;
        if (nd > 8) nd = 8;
        for (cl_uint i = 0; i < nd; i++) {
            char name[256] = {0}, ver[256] = {0}, drv[256] = {0}, cver[256] = {0};
            cl_device_type ty = 0; cl_uint cu = 0;
            clGetDeviceInfo(devs[i], CL_DEVICE_NAME, sizeof name, name, NULL);
            clGetDeviceInfo(devs[i], CL_DEVICE_VERSION, sizeof ver, ver, NULL);
            clGetDeviceInfo(devs[i], CL_DRIVER_VERSION, sizeof drv, drv, NULL);
            clGetDeviceInfo(devs[i], CL_DEVICE_OPENCL_C_VERSION, sizeof cver, cver, NULL);
            clGetDeviceInfo(devs[i], CL_DEVICE_TYPE, sizeof ty, &ty, NULL);
            clGetDeviceInfo(devs[i], CL_DEVICE_MAX_COMPUTE_UNITS, sizeof cu, &cu, NULL);
            out(@"cl.device[%u]: %s | %s | driver %s | %s | type %s | CUs %u", i, name, ver, drv, cver,
                (ty & CL_DEVICE_TYPE_GPU) ? "GPU" : (ty & CL_DEVICE_TYPE_CPU) ? "CPU" : "other", cu);
        }
    }
}

// Displays: mode, refresh, VRR interval range and EDR headroom. Needs the GUI session (over ssh the
// screen list can be empty); no display serial or vendor/model ids are printed.
static void probeDisplay(void) {
    CGDirectDisplayID ids[16]; uint32_t n = 0;
    if (CGGetActiveDisplayList(16, ids, &n) != kCGErrorSuccess) n = 0;
    out(@"display.activeCount: %u", n);
    for (uint32_t i = 0; i < n; i++) {
        CGDisplayModeRef m = CGDisplayCopyDisplayMode(ids[i]);
        out(@"display[%u]: builtin %d main %d mode %zux%zu (pixels %zux%zu) refresh %.2f Hz", i,
            CGDisplayIsBuiltin(ids[i]), CGDisplayIsMain(ids[i]), m ? CGDisplayModeGetWidth(m) : 0,
            m ? CGDisplayModeGetHeight(m) : 0, m ? CGDisplayModeGetPixelWidth(m) : 0,
            m ? CGDisplayModeGetPixelHeight(m) : 0, m ? CGDisplayModeGetRefreshRate(m) : 0.0);
        if (m) CGDisplayModeRelease(m);
    }
    NSArray<NSScreen *> *screens = [NSScreen screens];
    out(@"nsscreen.count: %lu", (unsigned long)screens.count);
    for (NSUInteger i = 0; i < screens.count; i++) {
        NSScreen *s = screens[i];
        out(@"nsscreen[%lu]: maxPotentialEDR %@ maxEDR %@ maxReferenceEDR %@ refreshInterval min %@ max %@ granularity %@ maxFPS %@",
            (unsigned long)i,
            [s respondsToSelector:@selector(maximumPotentialExtendedDynamicRangeColorComponentValue)] ? @(s.maximumPotentialExtendedDynamicRangeColorComponentValue) : @"n/a",
            [s respondsToSelector:@selector(maximumExtendedDynamicRangeColorComponentValue)] ? @(s.maximumExtendedDynamicRangeColorComponentValue) : @"n/a",
            [s respondsToSelector:@selector(maximumReferenceExtendedDynamicRangeColorComponentValue)] ? @(s.maximumReferenceExtendedDynamicRangeColorComponentValue) : @"n/a",
            [s respondsToSelector:@selector(minimumRefreshInterval)] ? @(s.minimumRefreshInterval) : @"n/a",
            [s respondsToSelector:@selector(maximumRefreshInterval)] ? @(s.maximumRefreshInterval) : @"n/a",
            [s respondsToSelector:@selector(displayUpdateGranularity)] ? @(s.displayUpdateGranularity) : @"n/a",
            [s respondsToSelector:@selector(maximumFramesPerSecond)] ? @(s.maximumFramesPerSecond) : @"n/a");
    }
}

static void probeMetal(void) {
    NSArray<id<MTLDevice>> *devs = MTLCopyAllDevices();
    out(@"metal.deviceCount: %lu", (unsigned long)devs.count);
    id<MTLDevice> def = MTLCreateSystemDefaultDevice();
    out(@"metal.systemDefault: %@", def ? def.name : @"nil");
    for (NSUInteger i = 0; i < devs.count; i++) probeMetalDevice(devs[i], i);
}

int main(int argc, const char **argv) {
    @autoreleasepool {
        const char *a = argc > 1 ? argv[1] : "";
        if (!strcmp(a, "--metal4")) { probeMetal4(); return 0; }
        if (!strcmp(a, "--metal")) { probeMetal(); return 0; }
        if (!strcmp(a, "--vt")) { probeVideoToolbox(); return 0; }
        if (!strcmp(a, "--gl")) { probeOpenGL(); return 0; }
        if (!strcmp(a, "--cl")) { probeOpenCL(); return 0; }
        if (!strcmp(a, "--display")) { probeDisplay(); return 0; }
        if (*a) { fprintf(stderr, "unknown option %s\n", a); return 2; }
        out(@"probe: RB-0010 macos-gpu-probe v2");
        probeMetal();
        probeVideoToolbox();
        probeOpenGL();
        probeOpenCL();
        probeDisplay();
    }
    return 0;
}
