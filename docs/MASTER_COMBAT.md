# dev.30
Capture defect: combat-demo returned from _process before queue_redraw, so terrain layer moved while the main canvas remained the initial connecting screen. Engine marker was insufficient. Force redraw before capture; assert matching drawn tick, visible actor counts and changes, Chinese glyph coverage. CI must install Traditional Chinese fonts and inspect frame differences. 
2500x2000 experimental arena: sparse objects, bounded cache, current viewport 540 cells, initial combat near center, not yet multi-actor team simulation or full hierarchical pathfinding. 
