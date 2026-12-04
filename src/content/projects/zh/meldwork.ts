import meld from "../../../assets/images/projects/case-studies/meld.webp";
import ledger from "../../../assets/images/projects/case-studies/ledger.webp";
import type { ProjectContent } from "../../types";

import coordination from "../../../assets/images/projects/case-studies/coordination.webp";
import discussion from "../../../assets/images/projects/case-studies/discussion.webp";

export default {
  "title": "Meldwork",
  "theme": "dark",
  "tags": [
    "agent",
    "product",
    "vue"
  ],
  "description": "1.6k GitHub stars · 我做 Meldwork，起点是一个反复出现的小问题：让一个 Agent 写方案、另一个审阅，我总得复制材料，再把意见搬回来。Meldwork 把 Mac 上已有的 Agent 放进同一个工作组，让它们围绕同一份任务和材料推进。",
  "live": "https://ryder-sun.github.io/Meldwork/",
  "liveLabel": "产品主页",
  "closingLink": {
    "label": "探讨 Agent 工作流合作",
    "href": "mailto:sunminghao@zgci.ac.cn"
  },
  "components": [
    {
      "type": "text",
      "props": {
        "title": "项目背景",
        "text": "评审产品方案时，一个 Agent 读需求，另一个质疑草案，最后还得有人把意见送回起草者。Meldwork 把参与者、任务和材料放进 Mac 上的同一个工作组，让讨论可以沿着原来的草案继续。"
      }
    },
    {
      "type": "list",
      "props": {
        "title": "一份草案，三种协作方式",
        "size": "lg",
        "items": [
          "直接对话适合与一个 Agent 逐段打磨初稿。",
          "并行回答把同一份草案交给多个 Agent，方便对照各自独立提出的问题。",
          "自动讨论允许成员质疑提案、请求复核，并把修改意见交回给起草者。"
        ]
      }
    },
    {
      "type": "imageText",
      "props": {
        "imagePosition": "right",
        "src": meld,
        "alt": "三种协作方式，共用一份任务上下文",
        "component": {
          "type": "list",
          "props": {
            "title": "工作组里有什么",
            "items": [
              "选定的 Agent 和共同目标",
              "需求、草案与附件",
              "有明确访问权限的工作目录",
              "成员之间的协作与复核请求"
            ]
          }
        }
      }
    },
    {
      "type": "list",
      "props": {
        "title": "交付时怎样复核",
        "size": "lg",
        "items": [
          "写入工作区需要授权。缺少文件或需要取舍时，任务可以交回负责人决定。",
          "本地运行记录串起参与者、尝试和产物，方便追溯某次修改的来由。",
          "选用的 Agent 仍可能把材料发送给各自配置的模型服务。"
        ]
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": ledger,
        "alt": "从工作记录回到交付物",
        "caption": "从工作记录回到交付物"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "一份交付物怎样由多个 Agent 共同完成",
        "text": "以研究简报为例，先给参与者同一份任务和材料，让它们独立提出方案。进入共享讨论后，成员可以质疑证据、请求补充，再围绕同一份草案分工和复核。图中左列展示 Meldwork 的路径，另外两列分别展示以工作区和主管角色组织协作的方式。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": coordination,
        "alt": "协作模型 · 沿左列阅读 Meldwork 的交付流程",
        "caption": "协作模型 · 沿左列阅读 Meldwork 的交付流程",
        "originalLabel": "查看原图"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "看见分歧、阻塞和下一步是谁的工作",
        "text": "自动讨论界面的中栏保留发言和相互提问，右栏显示当前轮次、阶段和各个参与者的状态。审阅者可以定位谁在等待输出、哪次尝试失败，再结合已有材料判断是补充证据、调整权限，还是继续复核。交付时，团队可以沿记录找回修改的依据。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": discussion,
        "alt": "自动讨论 · 对话、参与者状态与运行记录",
        "caption": "自动讨论 · 对话、参与者状态与运行记录",
        "originalLabel": "查看原图"
      }
    }
  ],
  "source": "https://github.com/Ryder-Sun/Meldwork"
} satisfies ProjectContent;
