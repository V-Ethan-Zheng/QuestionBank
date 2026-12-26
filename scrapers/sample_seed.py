"""内置示例题目（支持数据结构 DS 与计算机网络 CN），用于快速体验与自检。"""

from __future__ import annotations

from db import QuestionBankDB

SAMPLE_QUESTIONS = [
    {
        "chapter": "02",
        "q_type": "SC",
        "content": "在一个长度为 n 的顺序表中，在第 i 个元素（1 <= i <= n+1）之前插入一个新元素时，需要向后移动的元素个数为（ ）。",
        "options": ["A. n - i", "B. n - i + 1", "C. n - i - 1", "D. i"],
        "answer": "B",
        "explanation": "顺序表插入位置 i（从 1 开始计数）时，原来下标为 i..n 的元素均需后移一位，共 n - i + 1 个元素。",
        "tags": ["顺序表"],
        "difficulty": 1,
        "source_name": "内置示例题",
    },
    {
        "chapter": "03",
        "q_type": "SC",
        "content": "若进栈序列为 1, 2, 3, 4，进栈过程中可以出栈，则下列不可能出现的出栈序列是（ ）。",
        "options": ["A. 1, 4, 3, 2", "B. 2, 3, 4, 1", "C. 3, 1, 4, 2", "D. 3, 4, 2, 1"],
        "answer": "C",
        "explanation": "当 3 最先出栈时，1 和 2 已经在栈中且 2 在 1 之上，因此 2 必须先于 1 出栈，不可能出现 3, 1, 4, 2。",
        "tags": ["栈与应用"],
        "difficulty": 1,
        "source_name": "内置示例题",
    },
    {
        "chapter": "06",
        "q_type": "FB",
        "content": "一棵具有 1025 个结点的完全二叉树，其叶子结点的个数为 ______。",
        "options": [],
        "answer": "513",
        "explanation": "完全二叉树中，当总结点数 n 为奇数时，没有度为 1 的结点，叶子结点数 n0 = (n + 1) / 2 = (1025 + 1) / 2 = 513。",
        "tags": ["二叉树性质"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
    {
        "chapter": "07",
        "q_type": "TF",
        "content": "对任意一个无向连通图，使用 Prim 算法和 Kruskal 算法求得的最小生成树一定完全相同。",
        "options": ["A. 正确", "B. 错误"],
        "answer": "B",
        "explanation": "错误。当图中存在权值相等的边时，最小生成树可能不唯一，Prim 与 Kruskal 得到的最小生成树总权值相同，但边集可能不同。",
        "tags": ["最小生成树"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
    {
        "chapter": "10",
        "q_type": "SA",
        "content": "请简述快速排序在最好情况和最坏情况下的时间复杂度，并说明快速排序是否为稳定排序。",
        "options": [],
        "answer": "最好时间复杂度 O(n log n)，最坏时间复杂度 O(n^2)；快速排序是不稳定的排序算法。",
        "explanation": "每次划分较均衡时递归深度为 O(log n)，总耗时 O(n log n)；若初始序列基本有序且每次选端点作枢轴，退化为 O(n^2)。划分交换可能改变相等元素的相对次序，故不稳定。",
        "tags": ["冒泡与快速排序", "排序稳定性与比较"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
]

CN_SAMPLE_QUESTIONS = [
    {
        "chapter": "01",
        "q_type": "SC",
        "content": "在 OSI 参考模型中，负责端到端可靠数据传输与流量控制的层次是（ ）。",
        "options": ["A. 物理层", "B. 数据链路层", "C. 网络层", "D. 传输层"],
        "answer": "D",
        "explanation": "传输层（Layer 4）提供进程到进程（端到端）的通信服务，典型协议 TCP 负责可靠传输、流量控制与拥塞控制。",
        "tags": ["网络体系结构与分层"],
        "difficulty": 1,
        "source_name": "内置示例题",
    },
    {
        "chapter": "03",
        "q_type": "MC",
        "content": "关于以太网交换机与集线器（Hub）的区别，下列说法正确的有（ ）。",
        "options": [
            "A. 集线器工作在物理层，所有端口共享一个冲突域",
            "B. 交换机工作在数据链路层，每个端口可以隔离冲突域",
            "C. 交换机能够隔离广播域，不需要划分 VLAN",
            "D. 交换机通过自学习建立 MAC 地址表进行帧转发",
        ],
        "answer": "ABD",
        "explanation": "集线器是物理层设备，所有端口属于同一冲突域和广播域；二层交换机能根据源 MAC 地址自学习转发表，隔离冲突域但默认不隔离广播域（需路由器或 VLAN）。",
        "tags": ["局域网与交换机"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
    {
        "chapter": "04",
        "q_type": "FB",
        "content": "已知某子网的 CIDR 地址块为 192.168.10.0/26，该子网中最多可分配给主机的 IPv4 地址数为 ______。",
        "options": [],
        "answer": "62",
        "explanation": "前缀长度为 26 位，主机位为 32 - 26 = 6 位，总地址数为 2^6 = 64，扣除全 0 网络地址与全 1 广播地址，可用主机地址数为 64 - 2 = 62。",
        "tags": ["IPv4与子网划分"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
    {
        "chapter": "05",
        "q_type": "TF",
        "content": "TCP 断开连接四次挥手中，主动关闭方在发送最后一个 ACK 报文后会进入 TIME_WAIT 状态并等待 2MSL。",
        "options": ["A. 正确", "B. 错误"],
        "answer": "A",
        "explanation": "正确。等待 2MSL（最长报文段寿命的两倍）既能保证最后一个 ACK 丢失时可重传，又能使本连接产生的所有旧报文段在网络中自然消逝。",
        "tags": ["TCP连接管理"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
    {
        "chapter": "06",
        "q_type": "SA",
        "content": "请简述在浏览器输入域名并访问网页时，DNS 域名解析与 HTTP 请求的基本协同过程。",
        "options": [],
        "answer": "首先通过本地缓存及递归/迭代 DNS 查询将域名解析为目标服务器的 IP 地址；随后客户端与该 IP 的 80（HTTP）或 443（HTTPS）端口建立 TCP 连接并发送 HTTP 请求报文，接收响应后渲染页面。",
        "explanation": "DNS 属于应用层辅助协议（通常基于 UDP 53 端口），负责域名到 IP 地址的映射；拿到 IP 后浏览器才能建立传输层 TCP 连接并开展 HTTP 报文交互。",
        "tags": ["DNS域名系统", "HTTP与Web"],
        "difficulty": 2,
        "source_name": "内置示例题",
    },
]


def seed_samples(db: QuestionBankDB) -> dict[str, int]:
    items = CN_SAMPLE_QUESTIONS if db.subject == "cn" else SAMPLE_QUESTIONS
    added = 0
    skipped = 0
    for q in items:
        _, created = db.add_question(**q)
        if created:
            added += 1
        else:
            skipped += 1
    return {"added": added, "skipped": skipped}
