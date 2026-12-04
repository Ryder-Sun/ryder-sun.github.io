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
        "title": "项目背景",
        "text": "同一项模型进展，可能同时出现在官方公告、产业报道和论文里。情报引擎把这些阅读入口放在一张工作台上，让研究者从当天的动态进入具体条目，再回到原文核对。"
      }
    },
    {
      "type": "list",
      "props": {
        "title": "从一条线索读到原始依据",
        "size": "lg",
        "items": [
          "从情报总览挑出近期动态或值得追踪的前沿主题。",
          "在 AI 资讯里按日期、信源筛选，选中条目即可并排阅读情报总结和关键发现。",
          "写简报前打开原文，核对摘要所依据的表述和数据。"
        ]
      }
    },
    {
      "type": "imageText",
      "props": {
        "imagePosition": "right",
        "src": intel,
        "alt": "资讯列表与阅读面板的设计示意",
        "component": {
          "type": "list",
          "props": {
            "title": "阅读工作台里有什么",
            "items": [
              "近期动态与前沿主题总览",
              "支持日期和信源筛选的 AI 资讯流",
              "产业动态与区域政策入口",
              "带分析、关键发现和原文链接的阅读面板"
            ]
          }
        }
      }
    },
    {
      "type": "list",
      "props": {
        "title": "下一步可以查什么",
        "size": "lg",
        "items": [
          "围绕团队关注的区域，确定需要持续追踪的产业和政策信源。",
          "在论文雷达里切换会议或主题，比较研究方向的分布。",
          "在机构流向图中聚焦一个机构，再挑选值得逐篇阅读的论文。"
        ]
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
    }
  ]
} satisfies ProjectContent;
