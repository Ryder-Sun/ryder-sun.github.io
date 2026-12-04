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
        "title": "Context",
        "text": "A model release can surface in an official announcement, an industry report and a paper on the same day. The reading desk brings these views together and gives each item a path back to its source."
      }
    },
    {
      "type": "list",
      "props": {
        "title": "From a signal to its source",
        "size": "lg",
        "items": [
          "Start in the overview to pick out a recent development or frontier topic.",
          "Filter AI news by date and source, then select an item to read its summary and key findings.",
          "Open the original article to verify a claim before using it in a briefing."
        ]
      }
    },
    {
      "type": "imageText",
      "props": {
        "imagePosition": "right",
        "src": intel,
        "alt": "Concept illustration of the feed and reading pane",
        "component": {
          "type": "list",
          "props": {
            "title": "Inside the reading desk",
            "items": [
              "Topic overview and recent developments",
              "AI news feed with source and date filters",
              "Industry developments and regional policy",
              "A reading pane with analysis and original links"
            ]
          }
        }
      }
    },
    {
      "type": "list",
      "props": {
        "title": "Where to look next",
        "size": "lg",
        "items": [
          "Scope industry and policy sources around the region your team follows.",
          "Switch venue or topic in the paper radar to compare the distribution of research.",
          "Focus on an institution in the flow chart, then decide which papers warrant a closer read."
        ]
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
    }
  ]
} satisfies ProjectContent;
