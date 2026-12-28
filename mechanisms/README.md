# Mechanism library

Short pages for the [engineer](../roles/engineer.md): which mechanism suits which job, the numbers to start from, what goes wrong and the small print that proves it. Open only the pages a design needs.

| Page | Covers |
| --- | --- |
| [Hinges](hinges.md) | Printed in place, metal pin, bending strip |
| [Latches](latches.md) | Snap arms, twist locks, over-centre latches |
| [Slides](slides.md) | Drawers, rails, followers, jamming |
| [Joints](joints.md) | Screws, inserts, dovetails, glue, wall mounts |
| [Springs](springs.md) | Metal and printed springs, clicks, feeding from a stack |
| [Turning](turning.md) | Threads, gears, racks, bearings, turntables, ratchets, ball joints |
| [Bought parts](bought-parts.md) | What is worth buying and how to offer it |

`hinge`, `thread`, `gear` and `rack` are ready-made in [tools/shapes.py](../tools/shapes.py). The tests check that they fit, move and need no supports. That is a check of the model, not of a print.

## How far to trust it

Nothing here has been tested on Matt's printer. Numbers are published starting values gathered on 2026-12-28, some of them read only as search excerpts. Advice without a number is engineering judgement, and worked examples are calculated.

When one of Matt's prints settles a number and Matt agrees to use it from now on, write it on that page's first line with the product, revision, material and date. It then beats the published value.

Keep each page under 4 KB and in the same order: choose, numbers, what goes wrong, test piece.

## Sources

- **Hinges:** [Loftsmith](https://loftsmith.com/guides/print-in-place-hinge), [Hubs FDM guide](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/), [3D Printer Stuff](https://www.3dprinterstuff.com/workshop/design-living-hinges-3d-printing), [CLT](https://www.clt3dprinting.com/blog/designing-living-hinges-for-fdm-3d-printing/)
- **Latches:** [Hubs snap fits](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/), KapyCAD on [leaf springs](https://kapycad.com/en/academy/joints/leaf-cantilever-spring), [bayonets](https://kapycad.com/en/academy/joints/bayonet-mount) and [draw latches](https://kapycad.com/en/academy/joints/over-center-draw-latch), [a printed bayonet](https://www.printables.com/model/1916691-reverse-twist-4-lug-bayonet-lock-mechanism-step-3m)
- **Slides:** [Linear Motion Tips](https://www.linearmotiontips.com/what-you-need-to-know-about-the-2-1-ratio/), [Accuride](https://www.accuride.com/en-us/resources/slide-guides), [3M UHMW tape](https://multimedia.3m.com/mws/media/2366160O/3m-uhmw-polyethylene-tape-5421.pdf)
- **Joints:** CNC Kitchen on [nuts and inserts](https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment) and [insert quality](https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive), [Accu insert holes](https://accu.co.uk/p/488-threaded-insert-hole-size-charts-for-3d-printing-pla-petg-resin), [Mint](https://docs.mint.gg/guides/3d-printing-large-parts-belt-printers-dovetails-and-epoxy-joints-guide), [crush ribs](https://hackaday.com/2020/10/15/adding-crush-ribs-to-3d-printed-parts-for-a-better-press-fit/), [a keyhole](https://www.printables.com/model/146312-keyhole-slot-for-wall-hanging)
- **Springs:** [Mint](https://docs.mint.gg/guides/3d-printing-functional-springs-compliant-mechanisms-and-living-hinges-guide), [Lee Spring](https://leespring.com/learn-about-constant-force-springs)
- **Turning:** Loftsmith on [threads](https://loftsmith.com/guides/3d-printed-threads), [gears](https://loftsmith.com/guides/3d-printed-gears), [bearing pockets](https://loftsmith.com/guides/bearing-pocket-size-3d-printing) and [ball joints](https://loftsmith.com/guides/print-in-place-ball-joint-sizes), [Engineer Dog gears](https://engineerdog.com/2017/01/07/a-practical-guide-to-fdm-3d-printing-gears/), [Mint bearings](https://docs.mint.gg/guides/3d-printing-608zz-ball-bearing-mounts-press-fit-seats-and-lazy-susans-guide), [printed bearings](https://www.innostation3d.com/blogs/3d-college/bearings-you-can-print-designing-sliding-surfaces-that-do-not-weld-themselves-shut), [ratchets](https://www.firgelliauto.com/blogs/engineering-calculators/ratchet-mechanism-calculator-tooth-load-and-size), [self-locking](https://wormgearmfg.com/blog/self-locking-worm-gears-guide/)
- **Bought parts:** [3M Bumpon](https://multimedia.3m.com/mws/media/175691O/3mtm-bumpontm-protective-products.pdf), [rubber feet](https://www.rubberdot.com/anti-slip-coefficient-calculator/), [friction table](https://www.engineeringtoolbox.com/friction-coefficients-d_778.html), [K&J Magnetics](https://www.kjmagnetics.com/blog/magnet-shear-force), [Marco Rubber](https://www.marcorubber.com/downloads/Marco-O-Ring-Gland-General-Design-Considerations.pdf), [McMaster-Carr plungers](https://www.mcmaster.com/products/ball-plungers/mount-type~press-fit/)
