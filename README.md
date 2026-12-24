# A Layman's Guide to the Dynamics of Cosmology

*In honor of Lucretius*

This repository hosts the free web edition and e-book of *A Layman's Guide to the Dynamics of Cosmology*, a primer on the expansion of the Universe for readers with high-school algebra and geometry.

- **Read online:** `index.html`, served by GitHub Pages.
- **E-book (EPUB):** `downloads/a-laymans-guide-to-the-dynamics-of-cosmology.epub`. It works with Apple Books and Kobo, and on Kindle through Send to Kindle.

## Free to use

From the author's preface:

> This book is offered gratis to everyone. Any interested party is invited to copy all or part of this work, add or subtract material in any amount and in any way, freely distribute to students or others in any form or in any part without citation, fix errors, change emphases, use or propagate in whole or in part in any way, and modify or improve as they like.

The book is dedicated to the public domain under [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). The author has chosen to remain anonymous.

## Building

`source/` holds the scripts that turn the manuscript into this site and the e-book. They use pandoc for the HTML, KaTeX (npm) for the equations, and `equations.json`, the shared LaTeX for every displayed equation, which the print edition uses too.
