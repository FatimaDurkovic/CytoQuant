// Functionalist pictograms. Each is drawn on a 24-unit square, black, 1.25 stroke, no fill decoration.
const S = (body, size = 24) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="#181818" stroke-width="1.25" aria-hidden="true">${body}</svg>`;

// Brand mark: a nucleus in telophase — one boundary, two chromatin masses, a division plane.
export const mark = (size = 22) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">
     <circle cx="12" cy="12" r="10.4" fill="none" stroke="#181818" stroke-width="1.5"/>
     <circle cx="8.2" cy="12" r="3.6" fill="#181818"/><circle cx="15.8" cy="12" r="3.6" fill="#181818"/>
     <line x1="12" y1="1.6" x2="12" y2="22.4" stroke="#181818" stroke-width="1.5"/></svg>`;

export const sym = {
  microscopy: S('<circle cx="12" cy="12" r="8"/><line x1="12" y1="1" x2="12" y2="7"/><line x1="12" y1="17" x2="12" y2="23"/><line x1="1" y1="12" x2="7" y2="12"/><line x1="17" y1="12" x2="23" y2="12"/>'),
  comparison: S('<rect x="2.5" y="5.5" width="12" height="12"/><rect x="9.5" y="6.5" width="12" height="12" stroke-dasharray="2 2"/>'),
  benchmark: S('<line x1="2" y1="21.5" x2="22" y2="21.5"/><rect x="4" y="12" width="4" height="9.5"/><rect x="10" y="5" width="4" height="16.5" fill="#181818"/><rect x="16" y="9" width="4" height="12.5"/>'),
  measurement: S('<path d="M4 15c0-6 4-10 9-10s7 4 6 8-5 7-9 7-6-1-6-5z"/><line x1="4" y1="22" x2="20" y2="22"/><line x1="4" y1="20.5" x2="4" y2="23.5"/><line x1="20" y1="20.5" x2="20" y2="23.5"/>'),
  robustness: S('<path d="M2 12h3l2-6 3 12 3-9 2 6 2-3h5"/><line x1="2" y1="21.5" x2="22" y2="21.5" stroke-dasharray="1.5 2"/>'),
  failure: S('<circle cx="12" cy="12" r="8.5"/><line x1="5.5" y1="18.5" x2="18.5" y2="5.5"/>'),
  dataset: S('<rect x="3" y="3" width="18" height="5"/><rect x="3" y="9.5" width="18" height="5"/><rect x="3" y="16" width="18" height="5" fill="#181818"/>'),
  documentation: S('<rect x="4.5" y="2.5" width="15" height="19"/><line x1="7.5" y1="7" x2="16.5" y2="7"/><line x1="7.5" y1="10.5" x2="16.5" y2="10.5"/><line x1="7.5" y1="14" x2="13" y2="14"/>'),
  segmentation: S('<path d="M3 12c0-5 4-9 9-9"/><path d="M12 3c5 0 9 4 9 9s-4 9-9 9-9-4-9-9" stroke-dasharray="2 2"/><line x1="12" y1="3" x2="12" y2="21"/>'),
};
