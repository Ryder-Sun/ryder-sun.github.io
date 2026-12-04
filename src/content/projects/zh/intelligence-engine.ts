import intel from "../../../assets/images/projects/case-studies/intel.webp";
import radar from "../../../assets/images/projects/case-studies/radar.webp";
import type { ProjectContent } from "../../types";

export default {
  "title": "情报引擎",
  "theme": "light",
  "tags": [
    "ai",
    "research",
    "next"
  ],
  "description": "面向追踪 AI 技术和区域产业的研究团队。我把每天要读的信源放进同一张工作台，让读者先判断什么值得关注，再回到原文核对。",
  "live": "https://ryder-sun-ai.com/intel/",
  "liveLabel": "演示版",
  "closingLink": {
    "label": "打开演示版",
    "href": "https://ryder-sun-ai.com/intel/"
  },
  "components": [
    {
      "type": "text",
      "props": {
        "title": "从一条消息读到原始依据",
        "text": "在 AI 资讯中按日期和信源筛选，点开条目，右侧即可阅读情报总结、分析与关键发现，再打开原文。产业动态与政策情报各有入口，合作时可以按客户所在区域讨论产业和政策信源范围。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": intel,
        "alt": "资讯列表与阅读面板的设计示意",
        "caption": "资讯列表与阅读面板的设计示意"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "从每天的更新找到主题",
        "text": "情报总览把当日动态与前沿主题放在同一入口。公开演示展示近期数据，适合先从一个感兴趣的主题进入，再读关联资讯。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": radar,
        "alt": "机构流向与论文分布的概念插图",
        "caption": "机构流向与论文分布的概念插图"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "用论文矩阵看研究分布",
        "text": "在论文雷达中切换会议或主题，比较研究分布，再用机构流向图聚焦某个机构。图表帮助提出下一步要查的问题，具体论文仍需逐篇阅读。"
      }
    }
  ]
} satisfies ProjectContent;
