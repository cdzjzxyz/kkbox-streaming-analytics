# DESIGN.md — 流媒体用户行为分析与流失预测平台（KKBox Obsidian Edition）

> 本规范约束 `frontend/` 下所有 Vue 3 页面、图表、表单与 AI 助手抽屉的视觉与布局标准，严格遵循 `frontend-design` 插件与 Obsidian Minimal 体系。

## 1. 视觉气质与主题
- **产品类型**：商业音乐流媒体订阅分析与实时流失预警工作台（WSDM KKBox）
- **视觉关键词**：极简暗黑 · 精密数据 · 克制留白
- **主题模式**：纯正中性炭黑（`#09090B` 画布 / `#0C0C0E` 左侧轨 / `#111114` 卡片表面），严禁深海蓝底（`#0f172a`）、紫绿发光球、重阴影与霓虹呼吸动画。

## 2. 色彩系统（60-30-10 + 单一主强调）
- **60% 画布**：`--bg-canvas: #09090b`
- **30% 表面容器**：`--bg-sidebar: #0c0c0e`、`--bg-surface: #111114`、`--bg-elevated: #18181b`、`1px solid rgba(255,255,255,0.07)` 细微光边 + `inset 0 1px 0 rgba(255,255,255,0.045)`
- **10% 主强调与低饱和语义色**：
  - 主 CTA / 选中态：`#fafafa` 白底 + `#09090b` 黑字
  - 留存 / 自动续费正向：`#34d399`
  - 高危流失 / 拦截警示：`#f87171`
  - 中等关注 / 折扣提示：`#f59e0b`

## 3. 排版、布局与滚动铁律
- **字体栈**：`'Inter', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif`，代码/ID/KPI 数值启用 `'JetBrains Mono', Consolas, monospace` + `font-variant-numeric: tabular-nums`。
- **最多 2 个常驻主栏**：`212px` 可折叠左侧导航轨 + `minmax(0, 1fr)` 主工作区；`DeepInsight AI 洞察` 作为按需滑出的 `420px` 右侧抽屉（默认收起，不挤压 `1280px` 笔记本主视野）。
- **单层滚动与细滚动条**：锁定 `html, body { height: 100%; overflow: hidden }` 与 `100dvh` 外壳，全局启用 `scrollbar-width: thin` 与半透明 `6px` 滑块；所有 Grid/Flex 子项显式设置 `min-width: 0`。
- **响应式断点**：`>= 1280px` 全宽双栏 / `<= 767px` 自动切换为底部导航栏，主操作按钮高度 `>= 40px`，零整页水平溢出。

## 4. 负面清单
- ❌ 严禁 Emoji 替代功能图标（统一使用 `15px–18px` 线性 SVG）。
- ❌ 严禁登录页大光球、脉冲呼吸动画、霓虹绿发光阴影与蓝底毛玻璃。
- ❌ 严禁三栏常驻挤压、双层滚动条或裸露系统白色粗滚动条。
- ❌ 每次 UI 改版必须在 `1280×800`、`1440×900`、`375×812` 三视口实机核验。
