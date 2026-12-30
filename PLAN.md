# Bloodnes plan

Start at the original README. Implement the hardware independently in Blood.
Use published hardware behavior and executable test ROMs as the specification.
Do not import another emulator's source. Keep ROMs, saves and captures local.

1. Parse cartridges, implement banked buses and test address translation.
2. Implement the NMOS instruction matrix and clock every access. Compare CPU
   registers, timing and video position at each of 8,991 nestest boundaries.
3. Generate NTSC pixels, interrupts, sprites and controller input. Exercise
   timing ROMs and two privately supplied cartridges on temporary copies.
4. Add native sound and interactive desktop output. Keep host IO separate.
5. Expose deterministic observations, inputs, conditional execution, debugging,
   snapshots and speculative search to agents. Verify branching against replay.
6. Expand diagnostics, fix mismatches and measure release throughput on this
   machine. Retain failures in the report. Never substitute FPS for accuracy.

A commercial compatibility claim needs extensive game and hardware comparisons.
Track supported boards, limits, test scope and benchmark conditions in Git.
