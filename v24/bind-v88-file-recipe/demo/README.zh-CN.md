# 本地文件工程练习（仅合成业务）
从完整或准确装有 FileScope 的精简工具链，执行（先将 B 设置为实际安装目录中的当前 bind）：
```sh
python /安装目录/bind-v88-file-recipe/demo/prepare-demo.py --bind "$B" --directory ./inventory-demo
"$B" project file review --recipe inventory-demo/recipe.json
```
第一条只复制已安装的精确原样例和未批准属性规则，形成本地配方，不建立工作区或批准。随后按 V88 README 中的 `start`，由练习者独立查看该合成业务规则并决定是否明确给出准确的两个摘要。实际 `start` 运行原11 Gate，建立新工作区，生成绑定新 ProgramPin 的未批准合同草稿；不要把该草稿摘要当作自动授权。再用 `cases`、有限输入 `finite-normal.csv` 或明确另行批准新合同后的 `new-small.csv` 练习。无原历史Store或绑定旧合同随本例带入。生产业务必须由业务负责人自行给规则，不适用此合成示例的批准。
