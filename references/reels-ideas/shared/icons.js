// Simple original glyphs (24x24, currentColor). Usage: <span class="icon" data-icon="heart"></span>
// Call fillIcons() once before building the timeline.
window.ICONS = {
  heart: '<path d="M12 21s-7.5-4.6-9.6-9.2C1 8.6 3 5 6.6 5c2.1 0 3.6 1.2 4.4 2.6h2C13.8 6.2 15.3 5 17.4 5 21 5 23 8.6 21.6 11.8 19.5 16.4 12 21 12 21z"/>',
  star: '<path d="M12 2.5l2.9 6.1 6.6.8-4.9 4.6 1.3 6.6L12 17.3l-5.9 3.3 1.3-6.6-4.9-4.6 6.6-.8z"/>',
  bolt: '<path d="M13.5 2L4 13.5h6.5L9.5 22 20 9.8h-6.6z"/>',
  play: '<path d="M8 5.2v13.6c0 .8.9 1.3 1.6.9l10.6-6.8c.6-.4.6-1.4 0-1.8L9.6 4.3C8.9 3.9 8 4.4 8 5.2z"/>',
  chat: '<path d="M12 3C6.5 3 2 6.8 2 11.5c0 2.6 1.4 4.9 3.6 6.5L5 21.5l4.1-2.2c.9.2 1.9.3 2.9.3 5.5 0 10-3.8 10-8.5S17.5 3 12 3z"/>',
  camera: '<path d="M9 4l-1.6 2H4.5A2.5 2.5 0 002 8.5v9A2.5 2.5 0 004.5 20h15a2.5 2.5 0 002.5-2.5v-9A2.5 2.5 0 0019.5 6h-2.9L15 4H9zm3 4.5a4.5 4.5 0 110 9 4.5 4.5 0 010-9zm0 2a2.5 2.5 0 100 5 2.5 2.5 0 000-5z" fill-rule="evenodd"/>',
  music: '<path d="M20 3v12.5a3 3 0 11-2-2.8V7.6l-8 1.8v8.1a3 3 0 11-2-2.8V5.4z"/>',
  home: '<path d="M12 3l9 7.6V20a1 1 0 01-1 1h-5.5v-6h-5v6H4a1 1 0 01-1-1v-9.4z"/>',
  cloud: '<path d="M18.5 19H7a5 5 0 01-.9-9.9A6.5 6.5 0 0118.6 8.5 5.3 5.3 0 0118.5 19z"/>',
  mail: '<path d="M3.5 5h17A1.5 1.5 0 0122 6.5v.3l-10 6.4L2 6.8v-.3A1.5 1.5 0 013.5 5zM2 9.2l10 6.4 10-6.4v8.3a1.5 1.5 0 01-1.5 1.5h-17A1.5 1.5 0 012 17.5z"/>',
  calendar: '<path d="M7 2h2v2h6V2h2v2h2.5A2.5 2.5 0 0122 6.5v13a2.5 2.5 0 01-2.5 2.5h-15A2.5 2.5 0 012 19.5v-13A2.5 2.5 0 014.5 4H7zM4 9v10.5c0 .3.2.5.5.5h15c.3 0 .5-.2.5-.5V9z"/>',
  check: '<path d="M9.2 16.6L4.6 12l-1.6 1.6 6.2 6.2L21 8 19.4 6.4z"/>',
  bell: '<path d="M12 22a2.5 2.5 0 002.5-2.5h-5A2.5 2.5 0 0012 22zm7-6V11a7 7 0 00-5.5-6.8V3.5a1.5 1.5 0 00-3 0v.7A7 7 0 005 11v5l-2 2v1h18v-1z"/>',
  user: '<path d="M12 12a4.5 4.5 0 100-9 4.5 4.5 0 000 9zm0 2c-4.4 0-8.5 2.2-8.5 5.3V21h17v-1.7c0-3.1-4.1-5.3-8.5-5.3z"/>',
  sparkle: '<path d="M10 2l1.8 5.6L17.5 9.5l-5.7 1.9L10 17l-1.8-5.6L2.5 9.5l5.7-1.9zM18.5 13l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9z"/>',
  arrowUp: '<path d="M12 3l7.5 7.5-1.8 1.8-4.4-4.4V21h-2.6V7.9l-4.4 4.4L4.5 10.5z"/>',
  plus: '<path d="M10.8 3h2.4v7.8H21v2.4h-7.8V21h-2.4v-7.8H3v-2.4h7.8z"/>',
  mic: '<path d="M12 2a3.5 3.5 0 013.5 3.5v6a3.5 3.5 0 01-7 0v-6A3.5 3.5 0 0112 2zm-7 9h2a5 5 0 0010 0h2a7 7 0 01-6 6.9V21h-2v-3.1A7 7 0 015 11z"/>',
  photos: '<g><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#ff9f0a"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#ffd60a" transform="rotate(45 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#34c759" transform="rotate(90 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#30b0c7" transform="rotate(135 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#0071e3" transform="rotate(180 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#af52de" transform="rotate(225 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#ff2d55" transform="rotate(270 12 12)"/><ellipse cx="12" cy="6.2" rx="2.6" ry="4.2" fill="#ff3b30" transform="rotate(315 12 12)" opacity=".9"/></g>',
  bag: '<path d="M8 7V6a4 4 0 018 0v1h3.2l1 14.5H3.8L4.8 7zm2 0h4V6a2 2 0 00-4 0z"/>',
  gear: '<path d="M10.5 2h3l.5 2.6 1.9.8 2.2-1.5 2.1 2.1-1.5 2.2.8 1.9 2.5.4v3l-2.5.5-.8 1.9 1.5 2.2-2.1 2.1-2.2-1.5-1.9.8-.5 2.5h-3l-.4-2.5-1.9-.8-2.2 1.5-2.1-2.1 1.5-2.2-.8-1.9L2 13.5v-3l2.6-.4.8-1.9-1.5-2.2L6 3.9l2.2 1.5 1.9-.8zM12 8.5a3.5 3.5 0 100 7 3.5 3.5 0 000-7z" fill-rule="evenodd"/>',
  pencil: '<path d="M15.6 3.4a2 2 0 012.8 0l2.2 2.2a2 2 0 010 2.8L9 20H4v-5z"/>',
  chart: '<path d="M3 20h3v-6H3zm5 0h3V9H8zm5 0h3V12h-3zm5 0h3V4h-3z"/>',
  globe: '<path d="M12 2a10 10 0 100 20 10 10 0 000-20zm6.9 9h-3a15 15 0 00-1.3-6.1A8 8 0 0118.9 11zM12 4c.9 1.2 1.8 3.7 1.9 7h-3.8c.1-3.3 1-5.8 1.9-7zM9.4 4.9A15 15 0 008.1 11h-3a8 8 0 014.3-6.1zM5.1 13h3a15 15 0 001.3 6.1A8 8 0 015.1 13zm6.9 7c-.9-1.2-1.8-3.7-1.9-7h3.8c-.1 3.3-1 5.8-1.9 7zm2.6-.9a15 15 0 001.3-6.1h3a8 8 0 01-4.3 6.1z"/>',
  link: '<path d="M10.6 13.4a4 4 0 005.7 0l3.5-3.5a4 4 0 00-5.7-5.7l-1.4 1.4 1.4 1.4 1.4-1.4a2 2 0 012.8 2.8l-3.5 3.5a2 2 0 01-2.8 0zm2.8-2.8a4 4 0 00-5.7 0l-3.5 3.5a4 4 0 005.7 5.7l1.4-1.4-1.4-1.4-1.4 1.4a2 2 0 01-2.8-2.8l3.5-3.5a2 2 0 012.8 0z"/>',
  cursor: '<path d="M5 2.5v17.2l4.3-4.1 2.8 6.4 2.9-1.3-2.8-6.3H18z" fill="#000" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/>',
  hand: '<path d="M9.5 2.8a1.7 1.7 0 013.4 0V10l.3-.1a1.7 1.7 0 013.2.7l.1-.1a1.7 1.7 0 013.1 1v1.2a1.7 1.7 0 012.9 1.2v3.3c0 3.6-2.9 6.3-6.5 6.3h-1.6c-2.3 0-4.3-1.2-5.5-3.1L4.6 14a1.7 1.7 0 012.7-2l2.2 2.1z" fill="#fff" stroke="#000" stroke-width="1.3" stroke-linejoin="round"/>',
  spinner: '<g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 3v3" opacity="1"/><path d="M18.4 5.6l-2.1 2.1" opacity=".88"/><path d="M21 12h-3" opacity=".76"/><path d="M18.4 18.4l-2.1-2.1" opacity=".64"/><path d="M12 21v-3" opacity=".52"/><path d="M5.6 18.4l2.1-2.1" opacity=".4"/><path d="M3 12h3" opacity=".3"/><path d="M5.6 5.6l2.1 2.1" opacity=".2"/></g>',
  badge: '<path d="M12 1.8l2.4 1.8 3-.2.9 2.9 2.5 1.7-1 2.8 1 2.8-2.5 1.7-.9 2.9-3-.2L12 20.2l-2.4-1.8-3 .2-.9-2.9-2.5-1.7 1-2.8-1-2.8 2.5-1.7.9-2.9 3 .2z"/><path d="M10.6 14.3l-3-3 1.3-1.3 1.7 1.7 4-4 1.3 1.3z" fill="#fff"/>',
};
window.fillIcons = function (root) {
  (root || document).querySelectorAll('[data-icon]').forEach(function (el) {
    var p = window.ICONS[el.getAttribute('data-icon')];
    if (p) el.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg">' + p + '</svg>';
  });
};
