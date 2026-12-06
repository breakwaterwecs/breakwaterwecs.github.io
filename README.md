# Breakwater-integrated WECs database

Open-access database and map of Wave Energy Converters (WECs) integrated into
breakwaters: **https://breakwaterwecs.github.io/**

- **Map**: every project on a satellite map, filterable by technology and phase.
- **Database**: searchable, filterable table with references; downloadable as CSV.

## How to cite

Calheiros-Cabral, T., Rosa-Santos, P., Taveira-Pinto, F., Lara, J. L. (2025).
"Harnessing wave energy through breakwater integration: A review of technologies,
deployment strategies and an open-access database". *Renewable and Sustainable
Energy Reviews*, 223, 115975. https://doi.org/10.1016/j.rser.2025.115975

Citation metadata is also in [`CITATION.cff`](CITATION.cff) (GitHub shows a
"Cite this repository" button for it).

## Contributing

Suggestions and new projects are welcome through the form on the
[About page](https://breakwaterwecs.github.io/about.html) or by email to
breakwaterintegratedwecs@gmail.com.

## The data: `data.csv`

`data.csv` is the **only** copy of the data. The table, the map and the
home-page numbers are all built from it in the browser, so editing this file
and pushing is all that is needed to update the website.

Format: UTF-8, `;` as delimiter (opens directly in Excel set to a European
locale; otherwise use *Data → From Text/CSV* and pick semicolon).

| Column | Content |
|---|---|
| Year of installation/conception | Year (`2011`), decade (`1990s`) or `Unknown` |
| Year of decommissioning | Year, decade, `Unknown`, or `-` if not applicable (still in place, or never built) |
| Name | Unique project name; also used in links such as `map.html?site=Mutriku` |
| Technology | One or more of: `OWC`, `OTD`, `Single-reservoir OTD`, `Multi-reservoir OTD`, `Multiple oscillating bodies` |
| PTO | Power take-off, free text |
| Country, City | Free text (country as commonly named, e.g. `UK`) |
| Type of breakwater | One or more of: `None`, `Vertical`, `Rubble-mound` |
| Phase | `Conceptual`, `Existing`, `Decommissioned` or `Destroyed` |
| Injecting(/ed) electricity in grid | `Yes`, `No` or `Unknown` |
| Installed capacity (kW) | Number or `Unknown` |
| Capture width ratio (%) | Percentage (`26`), range (`60-90`) or `Unknown` |
| Comments | Free text (not shown on the website at present) |
| Relevant papers | Full URLs, preferably DOIs (`https://doi.org/...`) |
| Latitude, Longitude | Decimal degrees (WGS84) |
| Figure | File name of a photo in `images/` (case-sensitive) |
| Figure credit | Who owns the photo and its licence, e.g. `Claire Pegrum (2006), CC BY-SA 2.0`, or `Unknown` (then no credit is shown). Required when there is a Figure |
| Figure source | Optional URL of the original photo; the credit links to it |
| Ref_Installed capacity (kW) | Optional source for the capacity value; shown as a footnote [n] in the table |

Rules:

- **Unknown values** are written `Unknown` (never `?` or blank).
- **Several values** in one cell are separated by `;`, and the cell is then
  quoted, e.g. `"Wells turbine;Impulse turbine"`.
- Any `Ref_<column>` column adds footnotes to `<column>` in the table.
- A new Technology, Phase or breakwater type must be added to the lists in
  `scripts/validate_data.py`; a new Technology also needs a marker colour in
  `styles/WECintegratedBreakwaters_2_style.js` (the tests check this).
- Only add photos you may reuse (your own, CC-licensed, or with permission),
  and always fill in `Figure credit`.

### Editing safely

Excel can silently damage this file: with a Portuguese locale it may turn
`36.6` into `36,6`, drop the quotes around cells with several values, or
change the encoding. Safer options:

- Edit on github.com (pencil icon on `data.csv`); the Tests check runs on every
  change, or
- edit in VS Code with the *Rainbow CSV* extension (shows columns aligned).

If you do use Excel, save as *CSV UTF-8 (semicolon)* and always run
`python scripts/validate_data.py` before pushing: it catches all of the
problems above.

## Checking changes before they go live

GitHub Pages publishes the `main` branch. Work on another branch, check, then
merge into `main`.

### 1. Validate the data (seconds)

```bash
python scripts/validate_data.py
```

Add `--check-links` to also check every paper link (DOIs are checked against
the DOI registry).

### 2. Look at the site locally

```bash
python -m http.server 8000
```

Then open http://localhost:8000. (Opening the HTML files directly does not
work, because browsers block loading `data.csv` from disk.)

### 3. Run the automated tests

One-time setup:

```bash
pip install -r requirements-dev.txt
```

```bash
python -m playwright install chromium
```

Then:

```bash
pytest
```

This checks the data, then opens every page in a headless browser and checks
for errors, missing files, the table (search, filters, sorting, links), the
map (one marker per project, popups, every photo, filters, deep links) and
the phone layout. Screenshots of each page (desktop and phone) are saved to
`test-results/screenshots/`.

The same checks run automatically on GitHub (Actions tab) for every push and
pull request, with the screenshots attached to each run. A separate weekly
job checks that the paper links still work.

### 4. Preview online (optional)

To try a branch on your phone or share it with co-authors before merging, connect
the repository to [Netlify](https://www.netlify.com/) or
[Cloudflare Pages](https://pages.cloudflare.com/) (free): every branch
and pull request then gets its own preview URL. No build step is needed:
publish the repository root as-is.

## Maintenance

### Protect `main`

So that a broken `data.csv` can never reach the website: on GitHub go to
*Settings → Branches → Add branch protection rule*, branch name `main`, tick
*Require status checks to pass before merging* and select **test**. Changes then
go through a branch and pull request, and can only be merged once the tests pass.

### A DOI for every release (Zenodo)

1. Log in at [zenodo.org](https://zenodo.org) with your GitHub account.
2. In Zenodo, open *Account → GitHub* and switch this repository **On**.
3. On GitHub, create a release (*Releases → Draft a new release*, tag e.g.
   `v1.0`). Zenodo archives it within minutes and gives it a DOI.

The title, authors, licence and links come from `.zenodo.json`. Zenodo also
gives a "concept DOI" that always points to the latest version: cite that one
for the database in general.

## Repository layout

| Path | Purpose |
|---|---|
| `index.html`, `map.html`, `database.html`, `about.html` | The four pages |
| `data.csv` | The database |
| `images/` | Project photos and background |
| `resources/site.js`, `site.css` | Shared navbar and footer |
| `resources/wec-data.js` | Loads `data.csv` for every page |
| `resources/map-data.js` | Builds the map points and filters from `data.csv` |
| `layers/`, `styles/`, other `resources/` | Map setup (originally exported with qgis2web) and libraries |
| `scripts/validate_data.py` | Data checks |
| `tests/` | Automated tests |

## Licence

The website content and the data are licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), as stated on
every page. The [`LICENSE`](LICENSE) file (GPL-3.0) covers the code.
