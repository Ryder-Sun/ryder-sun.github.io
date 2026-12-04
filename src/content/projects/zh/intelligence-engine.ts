import intel from "../../../assets/images/projects/case-studies/intel.webp";
import radar from "../../../assets/images/projects/case-studies/radar.webp";
import type { ProjectContent } from "../../types";

import event from "../../../assets/images/projects/case-studies/event.webp";
import feed from "../../../assets/images/projects/case-studies/feed.webp";
import topic from "../../../assets/images/projects/case-studies/topic.webp";
import matrix from "../../../assets/images/projects/case-studies/matrix.webp";

export default {
  "title": "情报引擎",
  "theme": "light",
  "tags": [
    "ai",
    "research",
    "next"
  ],
  "description": "面向追踪 AI 技术和区域产业的研究团队。我把每天要读的信源放进同一张工作台，让读者先判断什么值得关注，再回到原文核对。",
  "live": "https://ryder-sun-ai.com/intel-preview",
  "liveLabel": "演示版",
  "closingLink": {
    "label": "打开演示版",
    "href": "https://ryder-sun-ai.com/intel-preview"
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
    },
    {
      "type": "text",
      "props": {
        "title": "从一次报道更新到事件时间线",
        "text": "以 Vera Rubin 平台为例，选中一个报道高峰，就能沿关键节点查看这一阶段的进展、报道日期和对应引文。做周报时，可以先回答「这次新增了什么」，再沿右侧报道核对出处。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": event,
        "alt": "事件追踪 · 报道趋势、关键节点与相关资讯",
        "caption": "事件追踪 · 报道趋势、关键节点与相关资讯",
        "originalLabel": "查看原图"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "读一篇资讯，先找值得核对的判断",
        "text": "左侧按日期和信源收窄阅读范围，右侧保留选中文章的总结、分析和关键发现。读模型测评时，可以先定位参数或性能判断，再打开原文核实测试条件，并决定是否引用。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": feed,
        "alt": "AI 资讯 · 信源筛选与并排阅读",
        "caption": "AI 资讯 · 信源筛选与并排阅读",
        "originalLabel": "查看原图"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "按主题回看一家公司发生了什么",
        "text": "OpenAI / ChatGPT 主题页把已审核事件放在大事记上，卡片标出每件事背后的报道数。要写公司观察时，可以先圈定日期和事件，再从下方按信源浏览相关动态，找到不同报道的切入点。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": topic,
        "alt": "前沿主题 · 大事记与按信源整理的动态",
        "caption": "前沿主题 · 大事记与按信源整理的动态",
        "originalLabel": "查看原图"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "沿研究方向找到值得读的论文",
        "text": "流向图连接研究方向、会议或期刊与署名机构；下方矩阵可按会议切换，查看机构分布。做领域调研时，可以先缩小阅读范围。多机构合著会产生重复的机构计数，未识别机构也单列，因此图块面积要结合统计口径解读。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": matrix,
        "alt": "论文雷达 · 方向、发表场所与署名机构",
        "caption": "论文雷达 · 方向、发表场所与署名机构",
        "originalLabel": "查看原图"
      }
    }
  ]
} satisfies ProjectContent;
