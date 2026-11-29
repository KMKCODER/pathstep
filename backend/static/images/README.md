# PathStep images

Put image files here. Django serves them under **`/static/images/`**.

## Folders

| Folder | Use for |
|--------|---------|
| `careers/` | Match-card photos (one per career) |
| `hero/` | Landing / hero visuals |
| `universities/` | University logos (e.g. `unza_logo.jpg`; set `logo_url` in `data/zambian_universities.json`) |
| `ui/` | UI images (the PathStep logo is a text wordmark, styled in CSS) |

## Suggested filenames (careers)

```text
careers/medical-doctor.jpg
careers/clinical-officer.jpg
careers/pharmacist.jpg
careers/software-engineer.jpg
careers/civil-engineer.jpg
careers/electrical-engineer.jpg
careers/accountant.jpg
careers/business-manager.jpg
careers/economist.jpg
careers/secondary-school-teacher.jpg
careers/agricultural-scientist.jpg
careers/lawyer.jpg
```

Prefer **JPG** or **WebP**, about **800×600** or wider, under ~300 KB each.

## Wire a career image

In `data/zambian_careers.json`, set `image_url` to the static path:

```json
"image_url": "/static/images/careers/medical-doctor.jpg",
"image_alt": "Doctor reviewing patient care"
```

Local URLs work the same as the current Unsplash links once the file exists in this folder.

## HTML / CSS examples

```html
<img src="/static/images/hero/campus.jpg" alt="Campus" />
```

```css
.hero-plane {
    background-image: url("/static/images/hero/campus.jpg");
}
```

After adding files, hard-refresh the browser (`Ctrl+F5`). On production, redeploy so the new static files are included.
