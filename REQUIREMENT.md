# 【S1-DD-028】会员空间平台 · 互动类型与沟通渠道字典

- pid: 2411 / 类别 other / 难度 easy
- 参考价: 6000 分; 托管 funded (escrow 3000)
- 工单截止: 2026-11-23T15:59:59
- 交付方式: platform_only / repo_visibility public
- 平台链接: null

## 需求描述

【项目背景】客户是一家商务会员空间（约 100 家会员企业），正在从「场地运营方」升级为「产业资源连接平台」（下称「会员空间平台」）：会员数据中台与 CRM、知识库与 SOP 工作台、资源对接与商机流转、招商业务员工作台、微信小程序会员端、官网、管理驾驶舱，以及一组 AI 辅助工具。系统私有化部署在客户自有云账号，数据主权归客户。第一期共 30 周、6 个阶段，拆成 1500 个独立工单，本单是其中之一，由核心团队统一验收、集成。
【统一技术约定】后端 Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16（pgvector）/ Redis；工作台前端 React + TypeScript + TDesign；小程序为微信原生 + TypeScript + TDesign 小程序组件。业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、updated_at、deleted_at（软删除）；金额一律以「分」存整数；配置与密钥只从环境变量读取；不得引入向境外发送数据的第三方 SDK；依赖其他工单的接口时，用接口桩或 mock 先行，并在 README 写明对接点。
【数据与保密】只用虚构的测试数据，不得使用任何真实个人信息或企业信息；交付物中不出现客户名称；本单信息仅用于完成本单。
【交付方式】代码：GitHub 仓库或 PR 链接（私有仓库请邀请审核），附 README（运行与测试方法）和测试结果；设计：Figma 链接或源文件；文档：Markdown、Word 或 PDF。
【所属阶段】Stage i 蓝图与命名 · 模块：数据字典与标签字典初稿
【本单范围】编写互动类型与沟通渠道两组字典，用于互动记录与健康分计算。互动类型写明是否计入「有效互动」及权重（如面谈 3、电话 2、微信 1、系统事件 0.5，数值为建议初值）；沟通渠道：面谈、电话、企业微信、个人微信、邮件、小程序消息、活动现场。每项写明编码、名称、是否计入有效互动、权重、说明。
【交付物】互动类型字典、渠道字典、有效互动口径说明
【依赖】无（可先用接口桩或 mock）

## 验收标准

1. 每个互动类型都写明是否计入有效互动与权重
2. 渠道不少于 7 种
3. 有效互动口径用一段话写清楚，并附 2 个虚构判定例子

## 验收示例

[]

## 工具提示

{
  "source": "treg.to",
  "catalog": "https://treg.to",
  "mcp": "https://treg.to/mcp/",
  "needs": [
    {
      "need": "Company enrichment",
      "need_key": "j:companies.enrich",
      "status": "ok",
      "tools": [
        {
          "id": "companyenrich.companies.enrich.bulk.start",
          "provider": "CompanyEnrich",
          "capability": "companies.enrich.bulk.start",
          "platform": "companies",
          "kind": "data",
          "usd": 0.0588,
          "unit": "record",
          "ok_rate": 1
        },
        {
          "id": "companyenrich.companies.enrich.bulk.results",
          "provider": "CompanyEnrich",
          "capability": "companies.enrich.bulk.results",
          "platform": "companies",
          "kind": "utility",
          "usd": 0,
          "unit": "call",
          "ok_rate": 1
        },
        {
          "id": "treg.companies.enrich",
          "provider": "treg",
          "capability": "companies.enrich",
          "platform": "companies",
          "kind": "routed",
          "usd": 0.0009,
          "unit": "call",
          "ok_rate": 0.9087
        }
      ]
    }
  ],
  "how_to_use": "Optional hints: these data tools are listed in the public treg.to catalog. Inspect one with `treg catalog get <id>` (treg CLI) or the treg MCP server https://treg.to/mcp/ using your own treg account; prices are treg's per-call USD prices and are paid by you. ClawHunt does not run, verify or endorse these tools; follow each platform's terms."
}
