/*! Scrutable 2.12.0. MIT license, copyright (c) 2026 Robert Hoekstra (Awry Labs). */
var e=`
.dial { display: grid; justify-items: center; } .dial > svg { max-width: 100%; overflow: visible; } .gauge > .figure { flex-direction: column; align-items: center; gap: 0; } .gauge > svg, .gauge > .figure.inside { grid-area: 1 / 1; } .gauge > .figure.inside { align-self: end; margin-bottom: 1.25rem; }
.dial text { fill: var(--soft); font: .8125rem var(--font); } .dial .good { fill: var(--tint); } .level .inside { fill: var(--wash); } .tube { fill: none; stroke: var(--edge); stroke-width: 1.5; }
@media (forced-colors: active) { .dial text { fill: CanvasText; } .dial .good, .level .inside { fill: Canvas; stroke: CanvasText; } .tube { stroke: CanvasText; } .dial .texture { display: none; } }
`;export{e as a};
