import meld from "../../../assets/images/projects/case-studies/meld.webp";
import ledger from "../../../assets/images/projects/case-studies/ledger.webp";
import type { ProjectContent } from "../../types";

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
        "title": "把工作交给一个小组",
        "text": "以评审一份产品方案为例。选定参与者，附上需求和草案，指定可读取的目录。想听独立意见时，用并行回答固定同一份问题；需要共同修订时，切到自动讨论，让成员提出修改、请求复核。简单问题可以直接和一个 Agent 对话。"
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": meld,
        "alt": "三种协作方式，共用一份任务上下文",
        "caption": "三种协作方式，共用一份任务上下文"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "哪些决定留给人",
        "text": "工作区写入需要主动授权。材料缺失、权限不足或方案取舍需要你决定时，工作组可以暂停。选用的 Agent 仍可能调用各自配置的模型服务。"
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
        "title": "从交付物往回看",
        "text": "运行记录把参与者、尝试、产物和等待人工决定的节点串起来。再次打开任务，可以找到上次卡在哪里，核对依据后继续。对于需要把研究、写作和审阅串起来的团队，这也是讨论合作的起点。"
      }
    }
  ],
  "source": "https://github.com/Ryder-Sun/Meldwork"
} satisfies ProjectContent;
