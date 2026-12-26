"""多学科复习题库：章节、题型与知识点标签体系（支持 数据结构 DS / 计算机网络 CN）。"""

from __future__ import annotations

from typing import Any

# ---- 数据结构（DS）章节与标签 ----
# 注：章节编号对应教材章节，第 8 章「动态存储管理」未单列，故从 07 跳至 09（共 9 章 + "00" 综合/未分类）。
CHAPTERS: dict[str, str] = {
    "01": "第1章 绪论与算法分析",
    "02": "第2章 线性表",
    "03": "第3章 栈和队列",
    "04": "第4章 串",
    "05": "第5章 数组与广义表",
    "06": "第6章 树和二叉树",
    "07": "第7章 图",
    "09": "第9章 查找",
    "10": "第10章 内部排序",
    "00": "综合 / 未分类",
}

DEFAULT_TAG_RULES: dict[str, dict[str, list[str]]] = {
    "01": {
        "时间复杂度": ["时间复杂度", "渐近", "大O", "O(", "执行次数", "频度"],
        "空间复杂度": ["空间复杂度", "辅助空间", "原地"],
        "数据结构基本概念": ["逻辑结构", "存储结构", "抽象数据类型", "ADT", "算法特性", "数据元素"],
    },
    "02": {
        "顺序表": ["顺序表", "顺序存储", "随机存取", "SeqList"],
        "单链表": ["单链表", "头结点", "头指针", "尾插", "头插", "LinkList"],
        "双向与循环链表": ["双向链表", "双链表", "循环链表", "dLinkList", "prior"],
    },
    "03": {
        "栈与应用": ["栈", "出栈", "入栈", "LIFO", "后进先出", "卡特兰", "共享栈"],
        "表达式求值": ["后缀表达式", "逆波兰", "中缀", "前缀", "括号匹配"],
        "递归": ["递归", "汉诺塔", "递归栈"],
        "队列与循环队列": ["队列", "循环队列", "FIFO", "先进先出", "队空", "队满", "链队"],
    },
    "04": {
        "串的基本操作": ["子串", "空串", "空格串", "串长", "模式串"],
        "KMP算法": ["KMP", "next数组", "nextval", "模式匹配", "BF算法"],
    },
    "05": {
        "数组与地址计算": ["行优先", "列优先", "存储地址", "二维数组"],
        "特殊矩阵与稀疏矩阵": ["对称矩阵", "三角矩阵", "三对角", "稀疏矩阵", "三元组", "十字链表"],
        "广义表": ["广义表", "表头", "表尾", "深度", "GetHead", "GetTail"],
    },
    "06": {
        "二叉树性质": ["完全二叉树", "满二叉树", "叶子结点", "度为2", "高度", "二叉树"],
        "二叉树遍历": ["先序", "中序", "后序", "层序", "前序", "遍历序列"],
        "线索二叉树": ["线索二叉树", "前驱线索", "后继线索", "中序线索"],
        "哈夫曼树与编码": ["哈夫曼", "Huffman", "赫夫曼", "带权路径长度", "WPL", "前缀编码"],
        "树与森林": ["森林", "孩子兄弟", "双亲表示法", "树转二叉树"],
    },
    "07": {
        "图的存储结构": ["邻接矩阵", "邻接表", "逆邻接表", "有向图", "无向图", "连通分量", "强连通"],
        "图的遍历": ["DFS", "BFS", "深度优先", "广度优先", "生成树"],
        "最小生成树": ["最小生成树", "MST", "Prim", "普里姆", "Kruskal", "克鲁斯卡尔"],
        "最短路径": ["最短路径", "Dijkstra", "迪杰斯特拉", "Floyd", "弗洛伊德"],
        "拓扑排序与关键路径": ["拓扑排序", "AOV", "AOE", "关键路径", "关键活动", "DAG"],
    },
    "09": {
        "顺序与折半查找": ["顺序查找", "折半查找", "二分查找", "判定树", "分块查找"],
        "二叉排序树": ["二叉排序树", "BST", "二叉搜索树"],
        "平衡二叉树与B树": ["平衡二叉树", "AVL", "平衡因子", "B树", "B+树", "红黑树"],
        "哈希表与ASL": ["哈希", "散列", "Hash", "冲突", "线性探测", "拉链法", "装填因子", "ASL", "平均查找长度"],
    },
    "10": {
        "插入与希尔排序": ["直接插入", "折半插入", "希尔排序", "Shell"],
        "冒泡与快速排序": ["冒泡排序", "快速排序", "快排", "枢轴", "基准", "QuickSort"],
        "选择与堆排序": ["简单选择", "堆排序", "大根堆", "小根堆", "建堆", "筛选"],
        "归并与基数排序": ["归并排序", "二路归并", "基数排序", "桶排序"],
        "排序稳定性与比较": ["稳定性", "稳定排序", "内部排序", "比较次数", "移动次数"],
    },
}

# ---- 计算机网络（CN）章节与标签 ----
CN_CHAPTERS: dict[str, str] = {
    "01": "第1章 体系结构与概述",
    "02": "第2章 物理层",
    "03": "第3章 数据链路层",
    "04": "第4章 网络层",
    "05": "第5章 传输层",
    "06": "第6章 应用层",
    "07": "第7章 网络安全",
    "00": "综合 / 未分类",
}

CN_TAG_RULES: dict[str, dict[str, list[str]]] = {
    "01": {
        "网络体系结构与分层": ["OSI", "TCP/IP", "五层", "协议", "服务", "接口", "封装", "PDU"],
        "交换方式": ["电路交换", "报文交换", "分组交换", "存储转发", "虚电路", "数据报"],
        "性能指标": ["带宽", "吞吐量", "时延", "传播时延", "发送时延", "RTT", "时延带宽积", "利用率"],
    },
    "02": {
        "信道容量与定理": ["奈奎斯特", "香农", "信噪比", "波特率", "比特率", "码元", "带宽"],
        "编码与调制": ["曼彻斯特", "差分曼彻斯特", "NRZ", "ASK", "FSK", "PSK", "QAM", "PCM"],
        "复用技术与物理设备": ["FDM", "TDM", "WDM", "CDM", "CDMA", "中继器", "集线器", "Hub", "双绞线", "光纤"],
    },
    "03": {
        "成帧与差错控制": ["透明传输", "字节填充", "零比特填充", "CRC", "循环冗余", "海明码", "奇偶校验", "FCS"],
        "流量控制与ARQ": ["停等", "滑动窗口", "GBN", "后退N帧", "SR", "选择重传", "信道利用率"],
        "介质访问控制": ["CSMA/CD", "CSMA/CA", "ALOHA", "争用期", "最小帧长", "退避", "冲突域", "隐蔽站"],
        "局域网与交换机": ["以太网", "MAC", "802.3", "802.11", "VLAN", "交换机", "自学习", "生成树", "PPP", "广播域"],
    },
    "04": {
        "IPv4与子网划分": ["IPv4", "子网掩码", "CIDR", "无分类编址", "最长前缀匹配", "IP分片", "MTU", "TTL"],
        "ARP/DHCP/ICMP/NAT": ["ARP", "RARP", "DHCP", "ICMP", "ping", "traceroute", "NAT", "私有地址"],
        "路由算法与协议": ["RIP", "OSPF", "BGP", "距离向量", "链路状态", "自治系统", "AS", "路由器", "转发表"],
        "IPv6与组播": ["IPv6", "组播", "IGMP", "隧道技术", "双协议栈", "SDN"],
    },
    "05": {
        "UDP协议": ["UDP", "伪首部", "无连接", "端口号", "复用", "分用"],
        "TCP连接管理": ["TCP", "三次握手", "四次挥手", "SYN", "ACK", "FIN", "TIME_WAIT", "MSL"],
        "TCP可靠传输与流量控制": ["序号", "确认号", "累积确认", "rwnd", "接收窗口", "超时重传", "快重传", "SACK"],
        "TCP拥塞控制": ["cwnd", "拥塞窗口", "慢开始", "拥塞避免", "快恢复", "ssthresh", "Reno", "Tahoe"],
    },
    "06": {
        "DNS域名系统": ["DNS", "域名", "递归查询", "迭代查询", "根域名", "权威域名"],
        "HTTP与Web": ["HTTP", "HTTPS", "Cookie", "Session", "持久连接", "非持久连接", "GET", "POST", "状态码"],
        "文件传输与邮件": ["FTP", "控制连接", "数据连接", "SMTP", "POP3", "IMAP", "MIME", "电子邮件"],
        "P2P与其他应用": ["P2P", "BitTorrent", "C/S", "Telnet", "SSH"],
    },
    "07": {
        "加密与数字签名": ["对称加密", "非对称加密", "公钥", "私钥", "RSA", "AES", "数字签名", "报文摘要", "CA", "数字证书"],
        "安全协议与防火墙": ["TLS", "SSL", "IPSec", "防火墙", "VPN", "入侵检测"],
    },
}

QUESTION_TYPES: dict[str, str] = {
    "SC": "单选题",
    "MC": "多选题",
    "TF": "判断题",
    "FB": "填空题",
    "COMP": "分录/综合题",
    "SA": "简答/应用题",
    "CODE": "算法/编程题",
}

STUDY_STATUSES: dict[str, str] = {
    "todo": "未做",
    "mastered": "已掌握",
    "wrong": "错题本",
    "starred": "收藏",
}

SUBJECTS: dict[str, dict[str, Any]] = {
    "cn": {
        "key": "cn",
        "name": "计算机网络",
        "prefix": "CN",
        "db_filename": "cn_question_bank.db",
        "chapters": CN_CHAPTERS,
        "tag_rules": CN_TAG_RULES,
    },
    "ds": {
        "key": "ds",
        "name": "数据结构",
        "prefix": "DS",
        "db_filename": "question_bank.db",
        "chapters": CHAPTERS,
        "tag_rules": DEFAULT_TAG_RULES,
    },
}


def detect_subject_from_code(code: str, default: str | None = "ds") -> str | None:
    """根据题目编码前缀（DS- / CN-）自动识别所属学科空间；未知前缀返回 default。"""
    upper = (code or "").strip().upper()
    for key, cfg in SUBJECTS.items():
        if upper.startswith(f"{cfg['prefix']}-"):
            return key
    return default


def infer_chapter_and_tags(
    text: str,
    explicit_chapter: str | None = None,
    *,
    chapters: dict[str, str] = CHAPTERS,
    tag_rules: dict[str, dict[str, list[str]]] = DEFAULT_TAG_RULES,
) -> tuple[str, list[str]]:
    """根据题干和解析文本自动推断章节与知识点标签。"""
    lowered = text.lower()
    chapter_scores: dict[str, int] = {}
    matched_tags: list[str] = []

    for chap, tag_map in tag_rules.items():
        for tag_name, keywords in tag_map.items():
            hits = sum(1 for kw in keywords if kw.lower() in lowered)
            if hits > 0:
                matched_tags.append(tag_name)
                chapter_scores[chap] = chapter_scores.get(chap, 0) + hits

    if explicit_chapter and explicit_chapter in chapters:
        final_chapter = explicit_chapter
    elif chapter_scores:
        final_chapter = max(chapter_scores.items(), key=lambda item: item[1])[0]
    else:
        final_chapter = "00"

    dedup_tags = list(dict.fromkeys(matched_tags))
    return final_chapter, dedup_tags
