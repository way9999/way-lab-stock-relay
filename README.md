# stock-relay

在多个仓库和需求点间调拨整件库存，列出缺货和结余。

状态为可本地运行的实验。需要 Python 3.10 或更高版本，仅用标准库。示例使用合成数据。

```sh
python -B project.py example.json
python -B selfcheck.py
```

supply 和 demand 为名称到非负整数数量的映射。routes 每项为 [仓库, 需求点, 容量, 单件成本]，每对地点最多一条路线，容量和成本均为非负整数。输出 shipments 中每项为 [仓库, 需求点, 件数]，另有 remaining、shortages 和 [缺货件数, 运输总成本]。

命令读取一份 UTF-8 JSON。baseline 和 candidate 返回两套方案。objective 按顺序最小化，第一项相同时再比较第二项。无效输入退出码为 2。

基线优先填满便宜路线，平局按起点和终点名称。精确算法反复寻找残量网络上的最低成本增广路径，允许撤回先前分配。适合小型单品网络，未包含固定发车费和运输时窗。

自检逐项核对基线决策和候选方案，在小规模输入上穷举最优目标。相同目标允许不同方案。许可证见 LICENSE。
