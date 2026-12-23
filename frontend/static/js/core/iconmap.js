'use strict';
(function () {
  var MAP = {
    sync: 'refresh-cw', refresh: 'refresh-cw', repeat: 'refresh-cw',
    undo: 'rotate-ccw', alert: 'circle-alert', file: 'file-text',
    card: 'credit-card', bag: 'store', 'shopping-bag': 'store', cart: 'shopping-cart',
    msg: 'headset', life: 'headset', pkg: 'package', box: 'package', trend: 'trending-up',
    edit: 'pen-line', gear: 'settings', bolt: 'zap', sliders: 'sliders-horizontal', filter: 'funnel'
  };
  window.ICON_MAP = MAP;
  for (var k in MAP) { if (P[MAP[k]]) P[k] = P[MAP[k]]; }
})();
