import sys

# Tente importar resource apenas se não estiver no Windows
if sys.platform != "win32":
    import resource
else:
    resource = None  # recurso indisponível no Windows


def get_ram_usage() -> float:
    """
    Mede o uso atual de RAM em MB (somente em Unix).
    """
    if resource is None:
        return 0.0
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return usage
