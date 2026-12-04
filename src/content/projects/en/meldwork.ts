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
  "description": "1.6k GitHub stars · I built Meldwork after spending too much time carrying drafts and feedback between agents. It brings the agent tools already on your Mac into one working group with a shared brief.",
  "live": "https://ryder-sun.github.io/Meldwork/",
  "liveLabel": "Product homepage",
  "closingLink": {
    "label": "Discuss an agent workflow",
    "href": "mailto:sunminghao@zgci.ac.cn"
  },
  "components": [
    {
      "type": "text",
      "props": {
        "title": "Give a group one brief",
        "text": "Take a product review. Select participants, attach the requirements and draft, and choose a directory. Concurrent Responses gives each agent the same starting point. Auto Discussion lets them propose edits and request peer review. Direct mode keeps a question with one agent."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": meld,
        "alt": "Three ways to work on the same brief",
        "caption": "Three ways to work on the same brief"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Keep decisions with the owner",
        "text": "Workspace writes are opt-in. Missing context, permissions or a tradeoff can bring the task back to you. Individual agents may still call their configured model providers."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": ledger,
        "alt": "The local record behind a deliverable",
        "caption": "The local record behind a deliverable"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Follow a deliverable back to its evidence",
        "text": "The local run ledger connects participants, attempts, artifacts and decisions. Return to a stalled review, inspect the evidence and pick up where the group stopped. This workflow is a starting point for teams combining research, writing and review."
      }
    }
  ],
  "source": "https://github.com/Ryder-Sun/Meldwork"
} satisfies ProjectContent;
