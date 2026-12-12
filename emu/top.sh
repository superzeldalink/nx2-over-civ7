# Sourced by the emulator scripts after HERE is set (this folder). Sets:
#   TOOLS  the tools' folder ( in a workspace, or the root of a clone of nx2-over-civ7)
#   TOP    the workspace: games/, sd/, logs/, nx2-flow/ (the folder above , or the clone itself)
#   E      the Lichii emulator: $NX2_EMU, or a folder named eglantine beside the workspace
TOOLS=$(cd "$HERE/.." && pwd)
case "$(basename "$TOOLS")" in nx2-fit) TOP=$(dirname "$TOOLS") ;; *) TOP=$TOOLS ;; esac
E=${NX2_EMU:-$(dirname "$TOP")/eglantine}
