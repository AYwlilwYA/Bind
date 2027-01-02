## 公开 extended-27 统一入口实际回归

真实 clean Git 28051e98fc2bd5225ce64de5a9114739b487e0de/tree8e469decfe332f8a2bb2755167f682a9a97588cb，根 bindlang SHA0867b554…5e26、dispatcher SHA53fb1084…f19f，current/unified helper SHA fab4e0a0…6501/15d245a4…95c3。直接使用公开根和原真实 current521 context 查询：默认17/7305B、显式radix-26/11158B、extended-27/11553B、精确UniqueI64唯一行570B，全部与已真实验证候选逐字一致，唯一库SHAfcbde5…e631。四项库查询均明确 approval_granted=false、workspace_created=false。原 branch verify --help、flow --help、file --help 也逐字一致。此次真实公开源码入口仅查库和帮助，不执行prepare/Gate、不建Store、不修改或迁移既有程序图。
