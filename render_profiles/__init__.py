bl_info = {
    "name": "Render Profiles",
    "author": "Micz",
    "version": (0, 6, 2),  # sync z version.ADDON_VERSION; zasady: CLAUDE.md
    "blender": (4, 2, 0),
    "location": "Properties > Render > Render Profiles",
    "description": "Profile renderu Cycles/EEVEE z szablonem nazw, importem/eksportem JSON i ustawieniami Cycles.",
    "category": "Render",
}

# Moduly z wlasnymi register()/unregister(). Kolejnosc ma znaczenie:
# properties (wlasciwosci sceny) -> operators -> handlers -> panels.
from . import profiles, properties, operators, handlers, panels

_modules = (properties, operators, handlers, panels)


def register():
    for module in _modules:
        module.register()


def unregister():
    for module in reversed(_modules):
        module.unregister()


if __name__ == "__main__":
    register()
