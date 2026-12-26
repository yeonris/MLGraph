import json
import subprocess
import sys
import tomllib
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters

from mlgraph.cli import main
from mlgraph.connect import ConnectError, connect, server_entry
from mlgraph import shared
from mlgraph.project import app_project, find_project, open_store
from mlgraph.server import make_server


def talk(project, *calls, server=None):
    """도구를 차례로 부르고 (오류인지, 글)을 모은다."""

    async def go():
        async with Client(server or make_server(project, "Claude Code")) as c:
            out = []
            for name, args in calls:
                r = await c.call_tool(name, args)
                out.append((r.is_error, "\n".join(x.text for x in r.content)))
            return out, await c.list_tools(), c.instructions

    return anyio.run(go)


BASE = dict(dataset="churn", metric="auc", config={"model": "rf", "depth": 3}, scores=[0.80, 0.81, 0.79, 0.80], seeds=[0, 1, 2, 3],
            n_train=80, n_test=20, margin=0.01)
NEXT = dict(dataset="churn", config={"model": "rf", "depth": 9}, scores=[0.90, 0.91, 0.895, 0.90], seeds=[0, 1, 2, 3], parent="exp-001",
            structure=[{"type": "RandomForest", "detail": "depth 9"}])


@pytest.fixture
def project(tmp_path):
    open_store(tmp_path, create=True).close()
    return tmp_path


def test_tools_are_labelled(project):
    _, tools, instructions = talk(project)
    hints = {t.name: t.annotations.read_only_hint for t in tools.tools}
    assert {n for n, ro in hints.items() if ro} == {"overview", "search_experiments", "get_experiment", "compare_experiments", "search_wiki", "read_wiki_page", "open_project", "search_findings"}
    assert {n for n, ro in hints.items() if not ro} == {"record_experiment", "link_experiments", "add_hypothesis", "add_interpretation", "add_lesson", "add_proposal", "add_user_opinion", "write_summary",
                                                        "save_wiki_evidence", "check_wiki_evidence", "write_wiki_page", "add_finding", "add_feature", "link_feature", "add_decision", "add_rule", "end_rule"}
    assert "mlgraph.run" in instructions and all(t.description for t in tools.tools)


def test_whole_loop(project):
    out, *_ = talk(
        project,
        ("overview", {}),
        ("record_experiment", BASE),
        ("add_hypothesis", {"title": "깊게 하면 오른다", "expect": "improve", "assumptions": ["행이 충분하다"]}),
        ("record_experiment", {**NEXT, "hypothesis": "hyp-1"}),
        ("add_lesson", {"text": "깊이 9가 낫다", "evidence": ["exp-002"], "about": "hyp-1"}),
        ("add_proposal", {"title": "깊이 15", "why": "더 오를 수 있다", "evidence": ["exp-002"], "lesson": "les-1"}),
        ("add_user_opinion", {"text": "깊이는 9로 두자", "about": "hyp-1", "stance": "agree"}),
        ("search_experiments", {"dataset": "churn", "min_score": 0.85, "uses": {"depth": 9}}),
        ("get_experiment", {"id": "exp-002"}),
        ("compare_experiments", {"id": "exp-002", "base": "exp-001"}),
        ("overview", {}),
    )
    assert not any(err for err, _ in out), out
    texts = [t for _, t in out]
    assert "지지함" in texts[3] and "exp-002" in texts[7] and "exp-001 [" not in texts[7]
    assert "AI가 옮겨 적음" in texts[8] and "RandomForest(depth 9)" in texts[8] and "depth: 3 → 9" in texts[9]
    assert "사용자의 의견" not in texts[4] and "깊이는 9로 두자" in texts[10].split("결론 1개")[0]
    with open_store(project) as s:
        assert s.get("les-1").provenance == "llm" and s.get("les-1").generator == "Claude Code" and s.get("les-2").provenance == "human"
        assert s.get("exp-001").generator == "Claude Code" and s.get("exp-001").data["source"] == "reported"


def test_combining_through_the_tool(project):
    out, tools, instructions = talk(
        project,
        ("record_experiment", BASE), ("record_experiment", NEXT),
        ("add_hypothesis", {"title": "둘을 합치면 더 낫다", "expect": "improve", "from_user": True}),
        ("record_experiment", dict(dataset="churn", config={"model": "mean"}, scores=[0.95, 0.96, 0.945, 0.95], seeds=[0, 1, 2, 3],
                                   combines=["exp-001", "exp-002"], hypothesis="hyp-1")),
        ("get_experiment", {"id": "exp-003"}),
        ("record_experiment", {**BASE, "combines": ["exp-001"]}),
    )
    assert [e for e, _ in out] == [False] * 5 + [True]
    assert "가장 좋은 exp-002보다 +0.05" in out[3][1] and "지지함" in out[3][1] and "합친 실험: exp-002, exp-001" in out[4][1]
    assert "combines" in instructions and "둘 이상" in out[5][1]


def test_unscored_and_links_through_the_tool(project):
    out, *_ = talk(
        project,
        ("record_experiment", dict(dataset="churn", config={"what": "eda"}, finding="행 절반이 겹친다")),
        ("record_experiment", {**BASE, "links": {"motivated_by": ["exp-001"]}}),
        ("link_experiments", {"id": "exp-002", "kind": "builds_on", "target": "exp-001", "note": "정리한 데이터"}),
        ("link_experiments", {"id": "exp-002", "kind": "builds_on", "target": "exp-001"}),
        ("get_experiment", {"id": "exp-002"}), ("search_experiments", {"outcome": "unscored"}),
        ("link_experiments", {"id": "exp-002", "kind": "compared_to", "target": "exp-001"}),
        ("record_experiment", dict(dataset="churn", config={})),
    )
    texts = [t for _, t in out]
    assert [e for e, _ in out] == [False] * 6 + [True] * 2, out
    assert "점수 없음" in texts[0] and "add_interpretation" not in texts[0] and "이미 있어" in texts[3]
    assert "이어받음 exp-001(정리한 데이터); 동기 exp-001" in texts[4] and "행 절반이 겹친다" in texts[5] and "finding" in texts[7]
    with open_store(project) as s:
        assert {e.provenance for e in s.edges(rel="builds_on") + s.edges(rel="motivated_by")} == {"llm"}
    assert main(["unlink", "exp-002", "builds_on", "exp-001", "--project", str(project)]) == 0
    assert main(["unlink", "exp-002", "builds_on", "exp-001", "--project", str(project)]) == 2


def test_interpretation_through_the_tool(project):
    note = {"experiment": "exp-002", "summary": "깊은 트리가 도움이 됨", "detail": "얕은 트리는 관계를 덜 배운 것으로 보입니다."}
    out, *_ = talk(
        project, ("record_experiment", BASE), ("record_experiment", NEXT), ("add_interpretation", note),
        ("get_experiment", {"id": "exp-002"}), ("search_experiments", {"text": "덜 배운"}), ("overview", {}),
        ("add_interpretation", {**note, "experiment": "exp-009"}), ("add_interpretation", {**note, "summary": "가" * 81}),
    )
    texts = [t for _, t in out]
    assert [e for e, _ in out] == [False] * 6 + [True] * 2 and "add_interpretation(experiment='exp-002')" in texts[1]
    assert "해석 int-1 (LLM의 해석, Claude Code): 깊은 트리가 도움이 됨. 얕은" in texts[3]
    assert "조건에 맞는 실험 1개" in texts[4] and "해석: 깊은 트리가 도움이 됨" in texts[4] and "해석이 없는 실험 1개: exp-001" in texts[5]


def test_errors_tell_what_to_fix(project):
    out, *_ = talk(
        project,
        ("record_experiment", BASE),
        ("record_experiment", {**NEXT, "parent": "exp-009"}),
        ("add_lesson", {"text": "x", "evidence": ["exp-009"]}),
        ("add_lesson", {"text": "x", "evidence": []}),
        ("get_experiment", {"id": "nope"}),
        ("search_experiments", {"dataset": "chrun"}),
        ("add_user_opinion", {"text": "좋다"}),
        ("add_hypothesis", {"title": "a", "expect": "better"}),
    )
    assert [e for e, _ in out] == [False] + [True] * 7
    assert "exp-009" in out[1][1] and "있는 것: exp-001" in out[4][1] and "churn" in out[5][1]


def test_lesson_must_cover_every_test_of_the_hypothesis(project):
    """불리한 실험을 빼고 결론을 쓰지 못한다."""
    out, *_ = talk(
        project,
        ("record_experiment", BASE), ("add_hypothesis", {"title": "오른다", "expect": "improve"}),
        ("record_experiment", {**NEXT, "hypothesis": "hyp-1"}),
        ("record_experiment", {**NEXT, "config": {"model": "rf", "depth": 1}, "scores": [0.5, 0.51, 0.52, 0.5], "hypothesis": "hyp-1"}),
        ("add_lesson", {"text": "오른다", "evidence": ["exp-002"], "about": "hyp-1"}),
        ("add_lesson", {"text": "깊이에 따라 다르다", "evidence": ["exp-002", "exp-003"], "about": "hyp-1"}),
    )
    assert out[4][0] and "exp-003 반박함" in out[4][1] and not out[5][0]


def test_real_process_over_stdio_with_korean_path(tmp_path, shared_home):
    project = tmp_path / "한글 폴더"
    project.mkdir()
    open_store(project, create=True).close()
    entry = server_entry("claude-code", project)
    out, *_ = talk(project, ("record_experiment", {**BASE, "note": "고객 이탈 예측"}), ("get_experiment", {"id": "exp-001"}),
                   server=StdioServerParameters(**entry, env={"MLGRAPH_HOME": str(shared_home)}))
    assert not out[0][0] and "고객 이탈 예측" in out[1][1]


def test_older_handshake_and_clean_stdout(project):
    """initialize로 시작하는 이전 방식의 앱도 붙는다. 표준 출력에는 JSON 줄만 나온다."""
    entry = server_entry("claude-desktop", project)
    sent = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "old", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "overview", "arguments": {}}},
    ]
    with subprocess.Popen([entry["command"], *entry["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        got = []
        for m in sent:
            p.stdin.write((json.dumps(m) + "\n").encode())
            p.stdin.flush()
            if "id" in m:
                got.append(json.loads(p.stdout.readline()))
        p.stdin.close()
        assert p.wait(20) == 0 and p.stdout.read() == b""
    assert got[0]["result"]["protocolVersion"] == "2025-06-18" and "아직 기록이 없습니다" in got[1]["result"]["content"][0]["text"]


def test_two_writers_at_once(project):
    """학습 여러 개가 동시에 끝나도 번호가 겹치거나 빠지지 않는다."""
    code = ("import mlgraph, sys\nfor i in range(5):\n"
            " mlgraph.log(dataset='d', metric='auc', config={'w': sys.argv[1], 'i': i}, scores=[0.5], project=sys.argv[2], quiet=True)")
    jobs = [subprocess.Popen([sys.executable, "-c", code, str(w), str(project)]) for w in range(4)]
    assert [j.wait(60) for j in jobs] == [0] * 4
    with open_store(project) as s:
        assert [n.id for n in s.nodes("experiment")] == [f"exp-{i:03d}" for i in range(1, 21)]


def test_connect_keeps_other_settings(shared_home):
    path = shared_home / "CLAUDE_CONFIG_DIR" / ".claude.json"
    path.parent.mkdir()
    path.write_text('{"mcpServers": {"other": {"command": "x"}}, "keep": "그대로"}', encoding="utf-8")
    connect("claude-code", dry_run=True)
    assert "mlgraph" not in path.read_text(encoding="utf-8")
    assert connect("claude-code")[2] is True and connect("claude-code")[2] is False
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"mcpServers": {"other": {"command": "x"}, "mlgraph": server_entry("claude-code")}, "keep": "그대로"}
    assert "--project" not in data["mcpServers"]["mlgraph"]["args"] and path.with_name(".claude.json.bak").exists()
    assert sorted(p.name for p in path.parent.iterdir()) == [".claude.json", ".claude.json.bak"]


def test_connect_codex_replaces_only_its_own_block(shared_home, monkeypatch):
    codex = shared_home / "CODEX_HOME" / "config.toml"
    codex.parent.mkdir()
    codex.write_text('model = "x"  # 그대로', encoding="utf-8")
    with monkeypatch.context() as m:
        m.setattr(sys, "executable", "old-python")
        connect("codex")
    codex.write_text(codex.read_text(encoding="utf-8") + '\n[mcp_servers.other]\ncommand = "y"\n', encoding="utf-8")
    assert connect("codex")[2] is True and connect("codex")[2] is False
    text = codex.read_text(encoding="utf-8")
    assert "# 그대로" in text and "old-python" not in text
    assert tomllib.loads(text)["mcp_servers"] == {"other": {"command": "y"}, "mlgraph": server_entry("codex")}


def test_connect_only_here(tmp_path):
    assert connect("claude-code", tmp_path)[0] == tmp_path / ".mcp.json" and connect("codex", tmp_path)[0] == tmp_path / ".codex" / "config.toml"
    with pytest.raises(ConnectError, match="폴더별 설정이 없습니다"):
        connect("claude-desktop", tmp_path)


@pytest.mark.parametrize("client,name,text", [("claude-code", ".mcp.json", "{oops"), ("claude-code", ".mcp.json", "[]"),
                                              ("claude-code", ".mcp.json", '{"mcpServers": {"mlgraph": {"command": "mine"}}}'),
                                              ("codex", ".codex/config.toml", "a = = 1"),
                                              ("codex", ".codex/config.toml", '[mcp_servers.mlgraph]\ncommand = "mine"\n')])
def test_connect_does_not_touch_what_it_does_not_understand(tmp_path, client, name, text):
    path = tmp_path / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConnectError):
        connect(client, tmp_path)
    assert path.read_text(encoding="utf-8") == text


def test_one_connection_serves_every_folder(tmp_path, shared_home):
    """앱이 연 폴더가 그대로 프로젝트가 되고, 기록하기 전에는 아무 폴더도 만들지 않는다."""
    env = {"MLGRAPH_HOME": str(shared_home)}
    for name in ("이탈", "가격"):
        (tmp_path / name).mkdir()
        server = StdioServerParameters(**server_entry("claude-code"), env={**env, "CLAUDE_PROJECT_DIR": str(tmp_path / name)})
        out, *_ = talk(None, ("overview", {}), server=server)
        assert not out[0][0] and name in out[0][1] and "아직 기록이 없습니다" in out[0][1] and not (tmp_path / name / ".mlgraph").exists()
        out, *_ = talk(None, ("record_experiment", BASE), server=server)
        assert not out[0][0] and (tmp_path / name / ".mlgraph" / "ontology.db").exists()
    assert [(p["name"], list(p["seen"])) for p in shared.projects()] == [("이탈", ["Claude Code"]), ("가격", ["Claude Code"])]


def test_unknown_folder_asks_instead_of_guessing(tmp_path):
    with open_store(tmp_path, create=True):
        shared.register(tmp_path, "이탈")
    (new := tmp_path.parent / "new-one").mkdir()
    out, *_ = talk(None, ("overview", {}), ("record_experiment", BASE), ("open_project", {"project": "없는 것"}), ("open_project", {"project": str(Path.home())}),
                   ("open_project", {"project": "이탈"}), ("record_experiment", BASE), ("open_project", {"project": str(new)}), ("overview", {}),
                   server=make_server(None, "Codex"))
    assert [e for e, _ in out] == [True, True, True, True, False, False, False, False]
    assert "open_project" in out[0][1] and str(tmp_path) in out[0][1] and "사용자 폴더" in out[3][1] and str(new) in out[7][1] and not (new / ".mlgraph").exists()


def test_which_folder_is_the_project(tmp_path, monkeypatch):
    repo, plain = tmp_path / "repo", tmp_path / "plain"
    tree = repo / ".claude" / "worktrees" / "a"
    for d in (repo / ".git" / "worktrees" / "a", repo / "src", tree, plain):
        d.mkdir(parents=True)
    (tree / ".git").write_text(f"gitdir: {repo.as_posix()}/.git/worktrees/a\n", encoding="utf-8")
    assert find_project(repo / "src") == repo and find_project(tree) == repo  # worktree는 지워지므로 원래 저장소에 둔다
    monkeypatch.chdir(plain)
    assert app_project() is None
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(plain))
    assert app_project() == plain
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(Path.home()))
    assert app_project() is None


def test_cli(tmp_path, capsys):
    assert main(["status", "--project", str(tmp_path)]) == 2
    assert main(["connect"]) == 2 and main(["connect", "claude-code"]) == 0 and main(["connect"]) == 0
    assert main(["init", "--project", str(tmp_path)]) == 0
    assert main(["status", "--project", str(tmp_path)]) == 0
    assert main(["show", "exp-001", "--project", str(tmp_path)]) == 2
    assert main(["status", "--project", str(tmp_path / "none")]) == 2
    assert "연결했습니다" in capsys.readouterr().out and Path(tmp_path / ".mlgraph" / "ontology.db").exists()
