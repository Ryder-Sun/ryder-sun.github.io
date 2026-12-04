import intel from "../../../assets/images/projects/case-studies/intel.webp";
import radar from "../../../assets/images/projects/case-studies/radar.webp";
import type { ProjectContent } from "../../types";

export default {
  "title": "Intelligence Engine",
  "theme": "light",
  "tags": [
    "ai",
    "research",
    "next"
  ],
  "description": "A reading desk for teams tracking AI research and regional industry. Follow the day’s signals, decide what deserves attention, then open the original source to check the details.",
  "live": "https://ryder-sun-ai.com/intel/",
  "liveLabel": "Live demo",
  "closingLink": {
    "label": "Open the live demo",
    "href": "https://ryder-sun-ai.com/intel/"
  },
  "components": [
    {
      "type": "text",
      "props": {
        "title": "Read one item all the way to its source",
        "text": "Filter AI news by date and source. Select an item to read its summary, analysis and key findings alongside the feed. Industry and policy each have a dedicated view. Regional source selection can be scoped with a partner."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": intel,
        "alt": "Concept illustration of the feed and reading pane",
        "caption": "Concept illustration of the feed and reading pane"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Follow a topic across daily updates",
        "text": "The overview brings recent developments and frontier topics together. Start with a topic in the public demo, then open related reporting for context."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": radar,
        "alt": "Concept illustration of institutional research flows",
        "caption": "Concept illustration of institutional research flows"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Explore the distribution of research",
        "text": "Switch venues or topics in the paper radar. Compare research patterns in the matrix and focus on an institution in the flow chart to decide which papers to investigate next."
      }
    }
  ]
} satisfies ProjectContent;
