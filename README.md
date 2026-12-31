# famtri

Your family's story, researched in real archives and shown as a website.

You talk to an AI coding assistant. It asks what your family knows, looks for the records, and builds the site: a family tree, a card for each person with their documents, stories, a timeline, a map and a searchable list.

**You don't need to know how to code.**

## What you need

- [Claude Code](https://claude.com/claude-code), the assistant that does the work (needs a paid Claude plan or API credit)
- [Node.js](https://nodejs.org) 20.19 or newer, to show the website
- [Python](https://www.python.org) 3 with the Pillow library (`pip install Pillow`)
- [Git](https://git-scm.com), to copy this project

## Start

1. Copy the project to your computer:
   ```bash
   git clone https://github.com/sergiocastrovale/famtri.git my-family
   cd my-family
   ```
2. Open the assistant:
   ```bash
   claude
   ```
3. Type:
   > Use the family-tree skill to start my family tree in this folder.

It will ask you questions first. Answer what you can.

**On Windows,** run this once before step 2. Without it Claude Code may not find the skills:

```bash
python family-tree/scripts/fix_windows_links.py
```

### Without Claude Code

Use any AI coding assistant that can read files and run commands on your computer. Open it in the folder from step 1 and send this one message:

> Read START-HERE.md, family-tree/SKILL.md and family-tree/ONBOARDING.md in this folder and follow them. Start my family tree here. First ask me the questions in ONBOARDING.md, a few at a time, in my language, and do not search for anyone before I answer. Check that Node.js and Python with Pillow are installed, and tell me how to install what is missing.

A chat that cannot open files or run commands can help with the questions and with reading a page, but it cannot build the website.

**The most useful thing you can tell it:** where your grandparents were born (the parish or village). That is what opens the archives.

Later, you can ask things like:

- "Go further back on my mother's side."
- "Find out what each person did for a living."
- "Show me the website."

## What you get

- **Every fact has a source.** A record, a picture of the page, or "told by the family".
- **Honest labels.** Each person shows how sure we are: proven, probable or possible.
- **Brothers and sisters too,** not just the direct line.
- **Portuguese or English** pages.
- **You can take it with you.** Ask for a GEDCOM file to open the tree in another program. Living people are left out unless you ask.

## What it looks like

All names, documents and newspapers below are **made up**, only for these screenshots. Your own project starts empty. The place names are real, for the map.

### Tree

Ancestors upwards, one colour per generation.

![Tree](screenshots/tree.jpg)

### Person card

Facts, how sure we are, sources, relatives and documents.

![Person card](screenshots/card.jpg)

### Stories

The things worth telling, each with its record.

![Stories](screenshots/stories.jpg)

### Documents

Every record and clipping in one place.

![Documents](screenshots/documents.jpg)

### Press

Newspaper mentions.

![Press](screenshots/press.jpg)

### Timeline

The family's events in order.

![Timeline](screenshots/timeline.jpg)

### Places

Where everyone lived, on a map.

![Places](screenshots/map.jpg)

### Branches

One ancestor line at a time.

![Branches](screenshots/pedigree.jpg)

### List

Everyone in a searchable table.

![List](screenshots/list.jpg)

### How it works

Explains the sources to your relatives.

![How it works](screenshots/how.jpg)

## Keep it private

Your family's names, documents and photos are saved in this folder.

- Never put your copy in a **public** place online. If you upload it to GitHub, make it **private**.
- The website stays on your computer unless you ask to put it online. Online, it needs a password. Its login page shows the first name of the main person, unless you ask to hide it.
- Living people are only searched if you say so. Children are never searched.
- Passwords are yours: you log in yourself. The assistant never needs them.

## Good to know

- **Built in Portugal.** The research guides cover every district, Madeira and the Azores, with the most detail for the north (Braga and Porto areas). For other countries the method and website work, but the assistant has to find the sources as it goes.
- Research takes many sessions. Some records are not online, and some certificates cost money.

## More

- [`START-HERE.md`](START-HERE.md): what is inside
- [`family-tree/SKILL.md`](family-tree/SKILL.md): the rules the assistant follows

## Licence

[MIT](LICENSE): use it, change it and share it, keeping the copyright notice. No warranty.
