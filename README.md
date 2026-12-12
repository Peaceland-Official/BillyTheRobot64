# BillyTheRobot64

A Super Mario 64 skin hack that puts Billy the Robot in the original game. The first prototype keeps Mario’s controls and joint animations, adds Billy’s original model, and gives Billy a subtle breathing loop while idle.

**Status:** Source checks passed. ROM build and in-game motion testing are pending. There is no playable release yet.

## Development

1. Set up the dependencies for the [Super Mario 64 decompilation](https://github.com/n64decomp/sm64).
2. Use a clean checkout of `n64decomp/sm64` at commit `9921382a68bb0c865e5e45eb594d9c64db59b1af`.
3. Run `python3 tools/install_billy.py /path/to/sm64` from this repository.
4. In the decomp checkout, keep your own unmodified US ROM locally as `baserom.us.z64`, then run `make VERSION=us COMPARE=0 -j4`.
5. Boot the resulting `build/us/sm64.us.z64` in an N64 emulator.

Only the hack code and eventual redistribution patch belong in version control. The base ROM and playable ROM builds are not release files.
