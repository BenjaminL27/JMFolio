# Folio

*For when you remember the number.*

Folio is a lightweight Windows app for organizing and reading the comics you keep on your PC. Give your ZIPs a searchable home, bring along your Excel catalog, and pick up on the page you left off.

## What it does

- **Import.** Add local ZIP archives and Folio-format Excel catalogs, or paste a listing screenshot to fill in metadata with on-device text recognition. Folio can crop a cover when it recognizes the layout.
- **Find.** Search by title, author, tag, or JM number. Click the number to copy it.
- **Read.** Turn pages one at a time or scroll continuously. Zoom in, go full screen, or jump to a page. Folio saves your place for each edition.
- **Export.** Save your catalog as an Excel workbook with filters and embedded cover thumbnails.

## Getting started

1. Install 64-bit Python 3.10 or newer on Windows with Tk and the `py` launcher.
2. Download and extract this repository, then run [Start Folio.cmd](Start%20Folio.cmd). The first launch needs internet to install dependencies.
3. Choose a library folder outside the repository. Use **Import files** to add a ZIP. A filename with the entry number matches automatically, and Folio prompts you for the number when needed.
4. Select an entry and click **Open / Resume**.

## Your library stays local

Cataloging and reading work offline after setup. No account required. Folio leaves your original archives in place and keeps its own copies in your library folder. To back up your collection and reading progress, close Folio and copy the entire library folder.

See [README.txt](README.txt) for the full reader shortcuts, screenshot workflow, and update instructions. The bundled OCR language data comes with an [Apache 2.0 license](tessdata/LICENSE.txt) and [third-party notice](tessdata/NOTICE.txt).
