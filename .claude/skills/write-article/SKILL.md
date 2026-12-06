---
name: write-article
description: Writes an SEO and GEO-ready article from a topic or a keyword, brief first. Usage /write-article "topic or keyword" [language]
argument-hint: '"<topic or keyword>" [language]'
context: fork
agent: content-writer
background: false
---

Article on: $0. Language: $1 (if empty, the language of the user's message).

Write the brief. If the user asked to skip the brief, write the article directly. Otherwise return the brief and ask for a go. Save the article in content/ and answer with the summary and the path.
