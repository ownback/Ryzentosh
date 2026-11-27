# RB-0003c: SMBIOS model choice

ADR: ADR-0003, question 3. Repo: Ryzentosh-EFI. Starts when RB-0003a and RB-0003b are done.

Compare MacPro7,1 with the other Tahoe-supported Intel models for this desktop (one external display, discrete AMD GPU, no internal panel, no T2) using the tables from 0003a and 0003b. Output: a recommendation with a parity score per model and a proposed supersession of ADR-0003. A model change, if any, is its own EFI PR with a regression boot. It is never combined with another change.
