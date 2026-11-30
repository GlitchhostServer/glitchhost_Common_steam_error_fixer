import sys

import pytest

from steamcachefix import steam

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux-Pfade")


def test_vulkan_and_gpu_caches_found_and_cleared(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    for d in ("mesa_shader_cache", "nvidia/GLCache", "AMD/VkCache", "radv_builtin_shaders64"):
        (cache / d).mkdir(parents=True)
        (cache / d / "x.bin").write_bytes(b"x" * 10)
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # keine echten Flatpak-Pfade
    monkeypatch.setattr(steam, "find_steam_roots", lambda: [])

    lib = tmp_path / "lib"
    (lib / "steamapps/shadercache/42/fozpipelines").mkdir(parents=True)
    game = steam.Game(name="G", library=lib, install_dir=lib / "steamapps/common/G", size=0, appid=42)

    found = {(t.category, t.path.name) for t in steam.cache_targets(game)}
    assert ("vulkan", "VkCache") in found
    assert ("vulkan", "radv_builtin_shaders64") in found
    assert ("gpu", "mesa_shader_cache") in found
    assert ("gpu", "GLCache") in found
    assert ("game", "42") in found

    for t in steam.cache_targets(game):
        steam._clear_dir(t.path)
    assert steam.cache_targets(game)  # Ordner bleiben bestehen ...
    assert all(t.size == 0 for t in steam.cache_targets(game))  # ... sind aber leer
