/* 칼럼 목록 페이지 — 카테고리 필터 + 더 보기
   (스크립트가 없어도 모든 글이 그대로 보이도록, 숨김은 여기서 처리한다) */
(function () {
  var list = document.getElementById('colList');
  if (!list) return;

  var cards = Array.prototype.slice.call(list.querySelectorAll('.col-card'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip[data-filter]'));
  var countEl = document.getElementById('colCount');
  var moreBtn = document.getElementById('colMore');
  var emptyEl = document.getElementById('colEmpty');
  var step = 9;
  var shown = step;
  var filter = 'all';

  function apply() {
    var matched = 0;
    var visible = 0;

    cards.forEach(function (card) {
      var ok = filter === 'all' || card.getAttribute('data-category') === filter;
      if (!ok) {
        card.hidden = true;
        return;
      }
      matched += 1;
      if (visible < shown) {
        card.hidden = false;
        visible += 1;
      } else {
        card.hidden = true;
      }
    });

    if (countEl) {
      countEl.innerHTML = '총 <b>' + matched + '</b>편';
    }
    if (emptyEl) {
      emptyEl.hidden = matched > 0;
    }
    if (moreBtn) {
      var wrap = moreBtn.parentNode;
      if (wrap) wrap.hidden = matched <= shown;
    }
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      filter = chip.getAttribute('data-filter') || 'all';
      chips.forEach(function (c) {
        c.setAttribute('aria-pressed', c === chip ? 'true' : 'false');
      });
      shown = step;
      apply();
    });
  });

  if (moreBtn) {
    moreBtn.addEventListener('click', function () {
      shown += step;
      apply();
    });
  }

  apply();
})();
