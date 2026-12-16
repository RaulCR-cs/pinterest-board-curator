# Privacy policy

Board Curator (pinterest-board-curator) by Raahul Chatupa. Last updated 16 December 2026.

Board Curator is a small open source tool I built as a student project for my coding portfolio. I use it on my own Pinterest account, where I keep mood boards for my design work and outfit ideas. It reads a board and suggests a new pin order so similar pins don't sit next to each other. All the code is public: https://github.com/RaulCR-cs/pinterest-board-curator

## Who uses it

Only me, on my own Pinterest account. There's no sign up, no public website login and no other users.

## What it reads

After I approve it through Pinterest's own sign in (OAuth), it reads:

- my list of boards (`boards:read`)
- the pins on one of my boards: title, description, alt text, link and image link (`pins:read`)

It asks for read access only. It can't create, edit, move or delete anything on Pinterest. I rearrange my boards by hand, using the plan it prints.

It never reads other Pinners' data.

## What it does with it

It groups the pins by topic or colour and saves a plan to my own laptop: a CSV, a JSON file and a small preview made of coloured squares. The preview has no pin images in it.

## What it doesn't do

- sell, share or rent any data
- show ads or track anyone
- train AI on anything
- upload anything to a server (there isn't one)

## Storage and deletion

Everything stays on my laptop in the project's `data` folder. My access token sits in a local `.env` file that is never committed to GitHub or shared. I can delete the saved files at any time. Removing the app under Pinterest settings, Security and logins, Apps, stops all access straight away.

## Changes

If the tool ever reads anything new, I'll update this page first and change the date at the top.

## Contact

Raahul Chatupa. Open an issue at https://github.com/RaulCR-cs/pinterest-board-curator/issues
