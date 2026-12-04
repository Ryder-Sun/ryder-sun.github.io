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
        "title": "Context",
        "text": "A product review often spans several tools. One agent reads the brief, another challenges the draft, and someone has to carry the feedback back to the writer. In Meldwork, the participants share the task and its supporting material on the same Mac."
      }
    },
    {
      "type": "list",
      "props": {
        "title": "One brief, three ways to work",
        "size": "lg",
        "items": [
          "Use Direct to work through a draft with one agent.",
          "Use Concurrent Responses to compare independent reviews of the same brief.",
          "Use Auto Discussion when reviewers need to challenge a proposal and ask for revisions."
        ]
      }
    },
    {
      "type": "imageText",
      "props": {
        "imagePosition": "right",
        "src": meld,
        "alt": "Three ways to work on the same brief",
        "component": {
          "type": "list",
          "props": {
            "title": "Inside a working group",
            "items": [
              "Selected agents and a shared goal",
              "Requirements, drafts and attachments",
              "A working directory with explicit permissions",
              "Peer contributions and review requests"
            ]
          }
        }
      }
    },
    {
      "type": "list",
      "props": {
        "title": "Reviewing the handoff",
        "size": "lg",
        "items": [
          "Workspace writes require permission. A missing file or a decision about scope can bring the task back to its owner.",
          "The local run ledger connects attempts, participants and artifacts so a reviewer can retrace a decision.",
          "Selected agents can still send material to their configured model providers."
        ]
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
    }
  ],
  "source": "https://github.com/Ryder-Sun/Meldwork"
} satisfies ProjectContent;
