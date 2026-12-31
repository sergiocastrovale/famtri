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

## Keep it private

Your family's names, documents and photos are saved in this folder.

- Never put your copy in a **public** place online. If you upload it to GitHub, make it **private**.
- The website stays on your computer unless you ask to put it online. Online, it needs a password. Its login page shows the first name of the main person.
- Living people are only searched if you say so. Children are never searched.
- Passwords are yours: you log in yourself. The assistant never needs them.

## Good to know

- **Built in Portugal.** The research guides cover Portuguese archives, with the most detail for the north (Braga and Porto areas). For other places the method and website work, but the assistant has to find the sources as it goes.
- Research takes many sessions. Some records are not online, and some certificates cost money.

## More

- [`START-HERE.md`](START-HERE.md): what is inside
- [`family-tree/SKILL.md`](family-tree/SKILL.md): the rules the assistant follows

## Licence

[MIT](LICENSE): use it, change it and share it, keeping the copyright notice. No warranty.
