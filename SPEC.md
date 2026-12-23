# What the package must do

This document fixes the goals and the connection with the app. It does not fix the order of work, the internal design or the viewer technology. To change a goal or the connection, open an issue first.

## Goals

**Read many kinds of input.** A folder, a CD or a ZIP. X-ray, CT, MRI, ultrasound, mammography, and single or multi-frame images, in grayscale and colour.

**Show previews.** The studies, their series and a small image of each.

**View like a doctor.**
- Scroll through slices, zoom, move, rotate and reset.
- Change window and level, with presets such as lung, bone and soft tissue for CT.
- Always show side markers and the main study information.
- Work with mouse, keyboard and touch.

**3D when possible, otherwise 2D.** The type of data decides:

| Data | View |
| --- | --- |
| CT or MRI with regular, parallel slices | 2D, three linked planes and a 3D volume |
| X-ray, mammography, a single image | 2D |
| Ultrasound or other video | 2D with playback |
| Missing or irregular slices | 2D, with the reason 3D is not available |

2D always works, and a first release with 2D only is already useful. 3D is offered only if the device has enough memory, and closing it frees the memory.

**Prepare an image for a multimodal model.** The user selects an image, and the package returns a normal picture and a short description without patient data.

## Architecture

```text
DICOM files -> reading -> list of studies ----> app: archive, patient, report
                  |
                  +----> decoded images ------> viewer: previews, 2D, 3D
                  |
                  +----> picture + description -> app: multimodal model
```

- **The app keeps the database.** The package has no database, accounts or network access, and never changes the source files.
- **Reading and viewing are separate.** The app can read a study without opening the viewer.
- **The viewer can be embedded** in a page of the app, on a computer or a phone, and works offline.

## Connection with the app

This is the only fixed part, because the app is built around it. You may add optional parameters and fields. To change what is here, propose it in an issue first.

**Try it with the [example app](example/).** It calls the package exactly as the real app will, with the same security rules. If your work runs there without changing the example, it fits.

### Python

The functions are in [`api.py`](src/dicom_viewer/api.py): `extract_zip`, `scan`, `frame`, `thumbnail`, `export` and `viewer_assets`. The tests show the expected behaviour. The app copies the original files into its own archive after `scan`, so `frame`, `thumbnail` and `export` must work on any path, one file at a time.

### Viewer

The folder `src/dicom_viewer/viewer/` contains `viewer.js`, `viewer.css` and everything they need. The app loads them with a plain `<script>` and `<link>`, then calls:

```js
const viewer = window.DicomViewer.mount(element, { study, loadFrame, locale });
viewer.selection();  // what the user is looking at
viewer.destroy();    // closes it and frees the memory
```

| Name | Meaning |
| --- | --- |
| `study` | One `Study` from `scan`, as JSON with the same field names |
| `loadFrame(sha256, index)` | Given by the app. A promise of one `Frame`, with the same field names and `pixels` as an `ArrayBuffer`. The viewer never fetches images by itself |
| `locale` | `"en"`, `"it"`, `"fr"` or `"es"`. Keep all texts in one file per language. English is enough to start; we can translate the others |
| `selection()` | `{ sha256, index, center, width, crop }`, ready for `export`; `crop` is `[x, y, width, height]` in original pixels, or `null` for the whole image. It returns `null` when the view is not an original image, as in 3D |

The pages of the app have strict rules:

- **No internet and no Node.** The app is installed with `pip` from a tagged commit. If a tool builds the viewer, commit the built files too.
- **Any address.** The files may be served under any folder, so they refer to each other with relative addresses.
- **Content security policy:** `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'`. It blocks inline scripts, `<style>` tags, `style="..."` in HTML, `eval`, `blob:` addresses and WebAssembly. Setting `element.style` from JavaScript, WebGL and workers loaded from their own file are allowed. **Many DICOM libraries need more than this: check before choosing one.** If a good library needs WebAssembly, ask in an issue; we can allow it.

### Who does what

| The app needs | It gets it from |
| --- | --- |
| Original files, without duplicates | The `sha256` of each file |
| One record per examination | Study identifier, date, description and type |
| The right **patient** | Name and birth date in the file. The user confirms; a mismatch is only a warning |
| The right **report** | Accession number, date and description. The app suggests, the user confirms |
| An image for a **model** | `export`, only for images the user selects |

## Requirements

1. **Nothing hidden.** A file that cannot be opened is listed with a reason: `not_dicom`, `damaged`, `no_image`, `unsupported_compression` or `unsupported_image`. A ZIP can also be `unsafe_archive` or `archive_too_large`.
2. **No silent loss.** The stored values are kept at their full depth, whether 8, 16 or 32 bits, integer or decimal, until the last step. The original file is always kept. See "Preserving the information".
3. **Correct image.** Slice order, brightness, negatives and names in any alphabet are right. A wrong image is worse than no image.
4. **Modest devices.** Listing a study never loads its images. 2D loads only what is near the current slice. Report memory and speed on a named device.
5. **Private.** The package puts no patient data in logs, errors, previews or exports. Text already printed inside a picture cannot be excluded, so it is declared.
6. **Safe.** A damaged or hostile file cannot crash the app, read outside its folder or fill the memory. The size of an image is checked in the header before decoding it. ZIP files are limited in size and number of files.
7. **Free to reuse.** Dependencies must allow use in an app that is not under the GPL. Name each new one and its licence in the pull request.

## Preserving the information

A CT usually stores 12 to 16 bits per pixel, and some images 32. A screen or a model often accepts 8, that is 256 shades. Some loss is then unavoidable, so it must be small, happen once and be declared.

- **Reading:** `frame` returns the stored values unchanged. Slope and intercept travel beside them and are not applied to them.
- **Viewing:** window and level are calculated from the full values each time. Changing them never works on an image already reduced to 8 bits.
- **3D:** if the graphics card cannot hold the full depth, the viewer says that the volume is reduced. The 2D view stays complete.
- **Previews:** they are always reduced, and are never used as a source for anything else.
- **Export:** one conversion, from the full values, at the highest depth the model accepts. No JPEG.

## Image for a multimodal model

A general multimodal model does not read DICOM. It needs a normal picture, so `export`:

1. takes the image, window and visible area that the user is looking at, as given by `selection()`. It is not rotated or flipped;
2. converts it to PNG with 16 bits if the model really uses them, otherwise 8. It is made smaller only if the model needs it, keeping the proportions, and never enlarged;
3. describes it in a few words: type of image, body part, plane (`axial`, `coronal`, `sagittal`, `oblique` or `null`) and window. The app adds the slice number;
4. leaves out name, identifiers, dates and institution;
5. reports whether the picture itself may contain text, such as a name printed on an ultrasound. DICOM files often do not say, and then the answer is "unknown". The app warns the user.

The description also states what was lost: `stored_bits`, `output_bits`, `window`, `clipped_share` (the share of pixels outside the window), `scale`, and `lossy_source` when the hospital had already compressed the image with loss. Without a chosen or suggested window, the full range of values is used and nothing is clipped.

One 8-bit window cannot show lung, soft tissue and bone together. When that matters, the user can export the same slice with several windows, as separate images.

For CT or MRI the user may select several slices. The package does not choose the "important" ones: that would be a medical judgement.

## Compressed images

The pixels inside a DICOM file can be stored in different ways. Start with uncompressed, RLE and standard JPEG. Hospitals also use:

| Format | Library to consider | Licence on its package page |
| --- | --- | --- |
| JPEG 2000 | `pylibjpeg-openjpeg` | MIT |
| JPEG-LS | `pyjpegls` | MIT |
| Lossless JPEG | `python-gdcm` | Apache-2.0 |

`pylibjpeg-libjpeg` also reads some of these, but it is under the GPL. Until a format is supported, the file is listed as `unsupported_compression`.

## Out of scope

Diagnosis, segmentation, clinical measurements, hospital network protocols and editing DICOM files.

## Ready for the app when

- all the tests pass on Windows and Linux, with no marker excluded;
- the example app works without internet, with a mouse and with the touch screen and size of a phone: open a study, change slice and window, zoom, send the image, close;
- public CT, MRI, X-ray and ultrasound studies look the same as in another viewer;
- a large CT study opens on a modest computer without filling its memory;
- a doctor has tried it.
