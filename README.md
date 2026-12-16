# One-Person Design House — Merged Multi-Agent SoC Program (GitHub Actions)

已將 **Issue Generator Agent** 整併進原本的 **One-Person Design House** 多代理協作架構，共用同一份 `program/` 單一真實來源（Single Source of Truth）與 `agents/` 角色規範。

## 整併後的目錄結構

```text
├── .github/workflows/
│   ├── daily-pm-sync.yml        # 每日排程 + 手動觸發：PM Agent 彙整進度、阻塞與風險
│   ├── issue-router.yml         # Issue 建立/標記 + 手動輸入編號：自動路由給對應 Agent
│   ├── issue-generator.yml      # 手動觸發：從專案狀態/風險/Gate 指標或自訂描述自動建單
│   └── gate-audit.yml           # 手動觸發：執行 Gate 1~4 關卡查核與報告產出
├── agents/
│   ├── pm_agent.md
│   ├── fe_rtl_agent.md
│   ├── dv_agent.md
│   ├── be_dft_agent.md
│   ├── post_si_agent.md
│   └── issue_generator_agent.md
├── scripts/
│   ├── run_agent.py             # 每日 PM 同步與 Issue 專責路由回覆
│   ├── issue_generator.py       # 讀取 program/ 真實狀態或 custom_prompt 產生並建立 Issue
│   └── gate_audit.py            # 四道 Gate 關卡查核與報告產出
└── program/
    ├── master_schedule.yaml
    ├── risk_register.yaml
    ├── spec/soc_spec_summary.md
    ├── dv/dv_status.yaml
    ├── be_dft/be_status.yaml
    ├── post_si/post_si_plan.yaml
    └── gate_reports/
```

## 重要更新
1. **`issue_generator.py` 直接讀取 `program/` 下的真實檔案**：`master_schedule.yaml`、`risk_register.yaml`、`dv/dv_status.yaml`、`be_dft/be_status.yaml`、`post_si/post_si_plan.yaml` 與 `spec/soc_spec_summary.md`，不再依賴假造的 `sample_state.yaml`。
2. **`issue-router.yml` 已支援 `workflow_dispatch`**：手動執行時輸入已存在的 Issue 編號（純數字，例如 `1`）即可分析。
3. **權限提醒**：請確認 Repo 的 **Settings → Actions → General → Workflow permissions** 已開啟 **Read and write permissions**。
