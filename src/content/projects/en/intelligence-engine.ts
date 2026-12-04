import intel from "../../../assets/images/projects/case-studies/intel.webp";
import radar from "../../../assets/images/projects/case-studies/radar.webp";
import type { ProjectContent } from "../../types";

import event from "../../../assets/images/projects/case-studies/event.webp";
import feed from "../../../assets/images/projects/case-studies/feed.webp";
import topic from "../../../assets/images/projects/case-studies/topic.webp";
import matrix from "../../../assets/images/projects/case-studies/matrix.webp";

export default {
  "title": "Intelligence Engine",
  "theme": "light",
  "tags": [
    "ai",
    "research",
    "next"
  ],
  "description": "A reading desk for teams tracking AI research and regional industry. Follow the day’s signals, decide what deserves attention, then open the original source to check the details.",
  "live": "https://ryder-sun-ai.com/intel-preview",
  "liveLabel": "Live demo",
  "closingLink": {
    "label": "Open the live demo",
    "href": "https://ryder-sun-ai.com/intel-preview"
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
    },
    {
      "type": "text",
      "props": {
        "title": "Follow an event through successive reports",
        "text": "In the Vera Rubin example, the reporting curve shows when coverage picked up. Select a milestone to read what changed, then follow the dated quotes and related stories. This gives a weekly briefing both a change to report and a source to cite."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": event,
        "alt": "Event tracker · coverage, milestones and sources",
        "caption": "Event tracker · coverage, milestones and sources",
        "originalLabel": "View full size"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Find the claim worth checking",
        "text": "Narrow the feed by date and source. The reading pane keeps the summary, analysis and findings beside the list. For a model review, pick out a performance claim, then open the article to check the test conditions before citing it."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": feed,
        "alt": "AI news · source filters and reading pane",
        "caption": "AI news · source filters and reading pane",
        "originalLabel": "View full size"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Build a timeline for a company",
        "text": "The OpenAI / ChatGPT topic puts reviewed events on a timeline and shows how many reports sit behind each one. Choose a date and event, then use the source filters below to compare how different outlets covered it."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": topic,
        "alt": "Frontier topics · reviewed events and related coverage",
        "caption": "Frontier topics · reviewed events and related coverage",
        "originalLabel": "View full size"
      }
    },
    {
      "type": "text",
      "props": {
        "title": "Trace a research area to its institutions",
        "text": "The flow chart links topics to venues and author affiliations. Filter the matrix by venue to see which institutions appear in the selected literature. A coauthored paper can count toward multiple institutions, and unresolved affiliations have their own category. Read the blocks with that counting rule in mind."
      }
    },
    {
      "type": "media",
      "props": {
        "type": "image",
        "src": matrix,
        "alt": "Paper radar · topics, venues and affiliations",
        "caption": "Paper radar · topics, venues and affiliations",
        "originalLabel": "View full size"
      }
    }
  ]
} satisfies ProjectContent;
