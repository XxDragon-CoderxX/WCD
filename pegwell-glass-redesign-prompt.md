# Pegwell redesign: glass, dynamic controls and page transitions

Give Pegwell a modern glass look with more dynamic, more intuitive controls. Keep the product, the pegboard idea, the planner, the data, the routes and all the logic exactly as they are.

**Where this fits.** `pegwell-claude-code-prompt.md` (saved as `docs/SPEC.md`) is still the spec. This file replaces its section 4 (colors, layout and shape, motion, and the "do not use" line about glass, blur, gradients and dark color) and the look of section 5. Where the two disagree, this file wins. Section 2's rules still stand: from scratch, no frameworks, separate languages, offline, WCAG 2.2 AA. First update `docs/SPEC.md` to match, so there is only one truth.

- If the site is already built, restyle it. Change views, CSS and front-end JavaScript only. All existing tests must still pass.
- If it is not built yet, build it from the spec with this look from the start.

**The visual target is `pegwell-glass-preview.html`.** Open it in a browser first. Use it: click every page, drag the dial, change days, add to the tray, and look at it at 390, 820 and 1440 wide. Match its look, spacing and feel. It is a one-file demo with sample data, so move its ideas into our real pages, real database and separate files. Do not paste it in whole, and do not copy its inline `style=""`.

**Tools.** Use the frontend-design skill for design decisions. This brief's direction wins wherever the skill advises against glass. Use Playwright to open the site, take screenshots and look at them after every visual change.

## 1. The look

A pegboard in lamp light, with glass panes floating in front of it.

- **Scene** (fixed, behind everything): deep green `#17493D` to `#0E2D26`, peg holes every 34 px, two oversized painted item outlines, and two or three soft pools of colored light. Each main page moves the light: amber and teal on the board, coral and plum on the planner, blue on an item.
- **Glass pane:** `rgba(8,32,26,.50)`, `backdrop-filter: blur(26px) saturate(150%)`, 1 px white border at 20% with a brighter 42% top edge, 28 px corners, one deep soft shadow, and a faint light that follows the pointer.
- **Solid white** is for the thing you have chosen or can grab: current tab, chosen day, dial knob, paper tags. **Yellow** `#FFC42E` with ink text is for the main action and for amounts. **Red** `#B3261E` with white text is for late tags. Shortages use `#FFB7A6` text.
- Text on glass is white at full strength, never grey. Two or three panes per screen, never a pane inside a pane.
- Corners: 28 px panes, 20 px controls inside them, fully round dock and switches, 5 px paper tags.
- Keep Atkinson Hyperlegible Next and the item drawings.

## 2. Fewer steps, clearer controls

- **Dock.** One floating glass bar replaces the header: The board, Plan an event, Tray with a live count. Account, My loans or Desk sit in a menu at its end. Top center on laptop and tablet, bottom on phones. How it works, Sources, Accessibility and Credits go in the footer.
- The board opens on the next Saturday with the headline saying what you are seeing: "Free on Saturday."
- Tap a day, see the board change. Tap an item, see its page. One yellow button per screen.
- The planner is one screen, not four questions. Everything updates as you touch it.

## 3. Dynamic components

| Component | Behavior |
|---|---|
| Day strip | White highlight springs to the chosen day. Items that leave lift and slide off; items that return drop on and swing. Only changed pegs move, 35 ms apart |
| Head-count dial | Drag, tap or use arrow keys, 10 to 200 people in steps of 5. Amber arc fills, ticks light up, the list recalculates live |
| Pull list | Numbers count up or down, rings show how much is free, rows slide in and out when you switch Outdoors or Serving food |
| Switches | Springy knob, whole row is tappable |
| Stock bars | 14 bars grow in turn on the item page, chosen day in yellow. Tapping a bar picks that day |
| Add to tray | The item itself arcs into the dock's tray and the count bumps. The button becomes "3 added to tray" |
| Reserve | Every planner item flies to the tray, then the button confirms |
| My loans | A ring that empties as the return date gets closer, with the days left in the middle |
| Desk | Approving or checking in slides the card to its next column with Undo. Late cards sit on top |
| Live change | When another device changes something, that peg glows once and then moves |
| Home | The live board, then the real dial as a working teaser, then the rest of the page on glass panes |

The dial is a `role="slider"` with `aria-valuetext` ("120 people"), plus minus and plus buttons beside it so nobody has to drag.

## 4. Page transitions

These are real pages from Flask, so use cross-document view transitions in CSS, with a little JavaScript for direction:

```css
@view-transition { navigation: auto; }
.dock   { view-transition-name: dock; }
.pane-a { view-transition-name: pane-a; }
.pane-b { view-transition-name: pane-b; }
::view-transition-group(*) { animation-duration: .52s; animation-timing-function: cubic-bezier(.22,.8,.2,1); }
::view-transition-group(dock) { border-radius: 999px; }
::view-transition-group(pane-a), ::view-transition-group(pane-b) { border-radius: 28px; overflow: clip; }
```

- The dock stays still. **The glass panes reshape** into the next page's panes while old content slips out and new content slides in. The item you tapped travels from its peg to its page, and back again.
- Going forward moves left; going back moves right.
- **Known trap, already hit while making the preview:** never put `view-transition-name`, `opacity`, `filter` or `will-change` on a parent of a glass pane. It silently switches off the blur. Name the panes themselves.
- Use `pageswap` and `pagereveal` to name the tapped item and set the direction. `pagereveal` fires before first paint, so register it from a small classic script in the `<head>`, in its own file.
- The dock highlight: remember the last tab in `sessionStorage` and spring from it on the new page.
- Each name may appear only once per page. Browsers without support simply change pages normally.
- Under 600 ms in all. Nothing blocks a fast second click.

## 5. Guardrails

- Measure contrast from screenshots, not from the CSS: hide the text, sample the brightest pixel behind it, and require 4.5 to 1. The preview passes at 5 to 1 or better. Add this as an automated test on every page at phone and laptop size.
- `prefers-reduced-transparency`, `prefers-contrast: more` and our own "higher contrast" setting turn panes solid `#0B2A23` with a white border.
- `prefers-reduced-motion` and our "less motion" setting make every change instant, including page changes.
- Nothing loops or plays by itself. No fade-in on scroll. Never change scroll speed.
- No more than four blurred panes on screen at once. Scrolling and dragging stay smooth on a phone.
- Forms and the board's list view sit on glass too, with solid white input fields and ink text.

## 6. Order of work

1. Update `docs/SPEC.md`, then tokens, scene, pane and dock. Screenshot and compare with the preview.
2. The board with its day strip. 3. The planner with its dial. 4. Item page and tray. 5. Page transitions. 6. Home, My loans, Desk, sign-in and supporting pages, all in the same system.
7. Run every test, the contrast test and the accessibility scan. Then use the whole site as a first-time visitor, list the ten weakest things you see, and fix them.

Do it all without stopping to ask. Log the work in `docs/AI_USE.md` and finish with screenshots of every page at three sizes.
