import json
import os
import pathlib
import requests


WORKSTREAM_LABEL_MAP = {
    "fe": "workstream:fe",
    "dv": "workstream:dv",
    "be-dft": "workstream:be-dft",
    "analog": "workstream:analog",
    "post-si": "workstream:post-si",
}


def load_text(path: str) -> str:
    p = pathlib.Path(path)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def build_program_context() -> str:
    sections = [
        ("Master Schedule", "program/master_schedule.yaml"),
        ("Risk Register", "program/risk_register.yaml"),
        ("Spec Summary", "program/spec/soc_spec_summary.md"),
        ("DV Status", "program/dv/dv_status.yaml"),
        ("BE / DFT Status", "program/be_dft/be_status.yaml"),
        ("Post-Si Plan", "program/post_si/post_si_plan.yaml"),
    ]
    parts = []
    for title, path in sections:
        content = load_text(path).strip()
        if content:
            parts.append(f"## {title}\n{content}")
    return "\n\n".join(parts)


def call_llm_json(system_prompt: str, user_prompt: str) -> dict:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    if not api_key:
        return {
            "title": "[PM->FE] Action required: review open blockers and gate criteria",
            "workstream": "fe",
            "labels": ["workstream:fe", "blocker"],
            "body": (
                "### 自動產生摘要（離線模式，未設定 LLM_API_KEY）\n\n"
                f"{user_prompt[:1500]}"
            ),
        }

    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        },
        timeout=60,
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(line for line in lines if not line.strip().startswith("```")).strip()
    return json.loads(raw)


def create_issue_if_not_exists(repo: str, token: str, title: str, body: str, labels: list[str]):
    if not repo or not token:
        print("Missing GITHUB_REPOSITORY or GITHUB_TOKEN; dry-run output:")
        print("TITLE:", title)
        print("LABELS:", labels)
        print("BODY:\n", body)
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

    existing = requests.get(
        f"https://api.github.com/repos/{repo}/issues?state=open&per_page=100",
        headers=headers,
        timeout=30,
    )
    if existing.status_code == 200:
        for item in existing.json():
            if "pull_request" not in item and item.get("title", "").strip() == title.strip():
                print(f"Skip duplicate issue #{item['number']}: {title}")
                return item

    payload = {"title": title, "body": body}
    if labels:
        payload["labels"] = labels

    created = requests.post(
        f"https://api.github.com/repos/{repo}/issues",
        headers=headers,
        json=payload,
        timeout=30,
    )
    created.raise_for_status()
    data = created.json()
    print(f"Created issue #{data['number']}: {data['title']}")
    return data


def main():
    repo = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    source_mode = os.getenv("SOURCE_MODE", "from_program_state").strip()
    target_ws = os.getenv("TARGET_WORKSTREAM", "auto").strip()
    custom_prompt = os.getenv("CUSTOM_PROMPT", "").strip()

    sys_prompt = load_text("agents/issue_generator_agent.md")
    program_ctx = build_program_context()

    if source_mode == "from_prompt":
        if not custom_prompt:
            raise ValueError("source_mode 為 from_prompt 時，必須提供 CUSTOM_PROMPT")
        user_prompt = (
            f"請根據以下工程描述產生一張 GitHub Issue（指定工作流：{target_ws}）：\n\n"
            f"{custom_prompt}\n\n"
            f"### 專案背景參考\n{program_ctx}"
        )
    else:
        user_prompt = (
            f"請掃描以下 SoC 專案狀態，挑出最需要建立追蹤 Issue 的阻塞或未達標項目（指定工作流：{target_ws}）：\n\n"
            f"{program_ctx}"
        )

    issue_obj = call_llm_json(sys_prompt, user_prompt)
    title = issue_obj.get("title", "[Auto-Agent] SoC Action Item")
    body = issue_obj.get("body", user_prompt)
    labels = list(issue_obj.get("labels") or [])

    if target_ws in WORKSTREAM_LABEL_MAP:
        ws_label = WORKSTREAM_LABEL_MAP[target_ws]
        if ws_label not in labels:
            labels.append(ws_label)

    create_issue_if_not_exists(repo, token, title, body, labels)


if __name__ == "__main__":
    main()
