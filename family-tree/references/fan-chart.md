# Ancestor fan: spec

The site has no fan at the moment. This is the spec to follow if one is built (depth control, click panel with recentre / card, back
navigation and breadcrumb, side-only modes, "from the children" mode, grandparent colours, zoom and pan).
Use it as the reference when changing the fan or building one elsewhere.

## Geometry
- SVG, centred on (0,0), angle 0 at the top, clockwise. Sweep 300 degrees from -150, leaving a gap at the
  bottom for the generation names.
- Binary slots: root = 1, father of k = 2k, mother = 2k+1. Generation g holds 2^g slots of 300/2^g degrees.
  Slots in the first half of a ring are the father's side.
- Ring edges: `[0,78,150,222,300,392,500,610,718,840,980,1120,1250,1370,1480,1580]`. Rings get wider
  outwards because labels turn radial and need length, not arc.
- Font size by generation: `[0,15,13.5,12.5,11.5,10.5,9.5,8.6,7.2,6,5,4.4,3.8,3.4,3]`.
- viewBox = outermost visible radius + 10, so fewer rings means bigger text.

## Labels
- g 1-2: name and surname on two curved `textPath`s; reverse the arc in the lower half so text is upright.
- g 3-4: two radial lines (name, surname in italic). g 5: first name only. g 6+: first name + last two surnames.
- Flip radial text by 180 degrees on the left half. Every slot has a `<title>` with full name, role and state.

## Encoding
- One hue per side (father, mother), fading about 8.5% per generation. Never a hue per person.
- Unknown parent: faint dashed slot, drawn only for g <= 5 or when the child is known. Empty outer rings are noise.
- Not `ok` status: dashed edge, desaturated, and a `?` after the name. Do not rely on colour alone.
- Repeated ancestor (pedigree collapse): a return-arrow mark on the first repeated person of the branch; hovering
  lights every occurrence. Explain all marks in the legend.

- **Extended:** the fan keeps one slot per ancestor. A person with known siblings gets "+N" after the name, and the click
  panel lists them. Siblings never get slots of their own.

## Interaction
- **Depth:** minus / plus buttons and "N of M generations". Default 7 (5 on phones), minimum 2, remembered in localStorage.
- **Recentre:** clicking a slot opens a small panel: Centre (only if the person has known parents) and Card.
  Centring changes the page-wide focus, so every other view follows. Clicking the centre circle opens the card.
- **Back:** each recentre pushes a history entry. Browser back, a visible back button, Backspace / Up arrow and a
  breadcrumb (Start > A > B) all work. Ignore the keys while an input, card or viewer has focus.
- **Modes:** whole tree / father's side / mother's side / from the children. Side modes recentre the fan only, not the page focus.
- When recentred, recompute the two side colours from the new root; otherwise halves show the wrong family.
- Zoom buttons, wheel, double-click, pinch and drag-pan when zoomed; the SVG fits its stage, so phones need no sideways scroll.
- Labels fit their arc: tangential (curved) text shrinks to the arc length; radial text shrinks to the ring width. Never clip.

## Check before shipping
- Changing depth or centre leaves no console errors and the count label is right.
- Back returns to the original root and hides the back button.
- The number of `?` slots equals the number of visible non-`ok` people.
- 390 px wide: no page overflow, only the fan scrolls sideways.
