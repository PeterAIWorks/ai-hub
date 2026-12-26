from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_root_files_exist() -> None:
    for name in ("README.md", "LICENSE", ".gitignore", "requirements.txt"):
        assert (ROOT / name).is_file(), name
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "AI Theme" in readme
    assert "AI Video" in readme
    assert "agents/ai-theme/" in readme
    assert "agents/ai-video/" in readme
    assert "AI 智能体统一命名规范" in readme


def test_agent_layout() -> None:
    for slug in ("ai-theme", "ai-video"):
        agent = ROOT / "agents" / slug
        assert (agent / "README.md").is_file()
        assert (agent / ".env.example").is_file()
        assert (agent / "prompts").is_dir()
        assert (agent / "workflow").is_dir()
        assert (agent / "examples").is_dir()
        assert any((agent / "prompts").glob("*.md"))
        env_text = (agent / ".env.example").read_text(encoding="utf-8")
        assert "sk-" not in env_text
