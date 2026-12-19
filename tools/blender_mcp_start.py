"""Start the Blender MCP add-on server (port 9876) in a headless Blender.

    xvfb-run -a blender --factory-startup --python tools/blender_mcp_start.py -- ~/blendermcp_addon.py &

The add-on file comes from github.com/ahujasid/mcp-for-blender (addon.py); the setup script downloads it.
"""
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("blendermcp_addon", sys.argv[sys.argv.index("--") + 1])
addon = importlib.util.module_from_spec(spec)
sys.modules["blendermcp_addon"] = addon
spec.loader.exec_module(addon)
addon.register()
addon.BlenderMCPServer(port=9876).start()
print("BLENDER MCP SERVER STARTED", flush=True)
