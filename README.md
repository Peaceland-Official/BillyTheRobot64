# BillyTheRobot64

A Super Mario 64 skin hack that puts Billy the Robot in the original game. The first prototype keeps Mario’s controls and joint animations, adds Billy’s original model, and gives Billy a subtle breathing loop while idle.

**Status:** The US revision 1.0 build was tested in Mupen64Plus at the original castle grounds. Billy can move and jump on Mario’s original skeleton, and has a subtle torso breathing loop while idle. The title screen and HUD are unchanged. Delta on iPad has not been tested.

## Development

1. Set up the dependencies for the [Super Mario 64 decompilation](https://github.com/n64decomp/sm64).
2. Use a clean checkout of `n64decomp/sm64` at commit `9921382a68bb0c865e5e45eb594d9c64db59b1af`.
3. From a Git checkout of this project, run `python3 tools/install_billy.py /path/to/sm64` from this repository.
4. In the decomp checkout, keep your own unmodified US ROM locally as `baserom.us.z64`, then run `make VERSION=us COMPARE=0 -j4`.
5. Boot the resulting `build/us/sm64.us.z64` in an N64 emulator.

Only the hack code and BPS patch belong in version control. The base ROM and playable ROM builds are not release files.
