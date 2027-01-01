# UI 布局问题定位法

[完整方法和案例](../project-cartographer/references/ui-layout-debug-method.md)由 project-cartographer 统一维护，包含以下排障路径和图表几何探查。先确定现象，再按对应路径逐层验证。

- **E8 底栏被推出视口**。从目标沿祖先检查高度约束、flex 收缩、最小高度和滚动容器。确认只有内容区滚动，底栏仍在视口内。见[案例 A](../project-cartographer/references/ui-layout-debug-method.md#三案例档案-a查询页底栏按钮被推出视口高度链缺失)。
- **E9 按钮留白不对称**。量上下间隙，对照行高、外边距和内边距，查同一选择器的历史覆盖。修后复量。见[案例 B](../project-cartographer/references/ui-layout-debug-method.md#四案例档案-b按钮缩小后周围留白不对称)。
- **E11 控件重叠**。先量矩形交集和实际根字号，再验证容器、断点与缩放。图表文字压线时核对画布半径和文本宽度。
