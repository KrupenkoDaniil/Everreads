// Демонстрационные библиографические данные для макета S-01.
const editions = [
  ['master','Мастер и Маргарита','Михаил Булгаков',2023,'Классика','АСТ',480,'9785171000002',4.9,124,'master-and-margarita','#ecdccd','В Москву приезжает таинственный незнакомец. Его появление переплетает судьбы жителей города с историей Мастера и Маргариты.'],
  ['witcher','Ведьмак. Последнее желание','Анджей Сапковский',2022,'Фэнтези','АСТ',352,'9785171000019',4.8,86,'the-witcher','#dce3d0','Геральт из Ривии странствует по городам и деревням. В каждой встрече ему приходится выбирать между долгом, состраданием и собственной свободой.'],
  ['whale','Моби Дик, или Белый кит','Герман Мелвилл',2020,'Приключения','Азбука',672,'9785171000026',4.7,51,'moby-dick','#d8e1df','Молодой моряк Измаил поднимается на борт «Пекода». Команда отправляется на поиски белого кита, которому капитан Ахав поклялся отомстить.'],
  ['picnic','Пикник на обочине','Аркадий и Борис Стругацкие',2024,'Фантастика','АСТ',224,'9785171000033',4.6,73,'roadside-picnic','#e4d9df','После загадочного посещения на Земле остаются Зоны. Сталкер Рэдрик Шухарт рискует жизнью, чтобы вынести оттуда непостижимые артефакты.'],
  ['trees','Тайная жизнь деревьев. Что они чувствуют, как они общаются — открытие сокровенного мира','Петер Вольлебен',2020,'Нон-фикшн','Эксмо',256,'9785171000040',4.6,38,'the-hidden-life-of-trees','#e3e1c8','Лесничий приглашает взглянуть на лес как на сообщество. Наблюдения за корнями, кронами и почвой открывают скрытые связи между деревьями.'],
  ['prince','Маленький принц','Антуан де Сент-Экзюпери',2025,'Сказка','Эксмо',112,'9785171000057',4.5,64,'the-little-prince','#ecddc6','Лётчик встречает в пустыне маленького путешественника. Их разговор становится историей о дружбе, заботе и ответственности.'],
  ['witcher-new','Ведьмак. Последнее желание','Анджей Сапковский',2025,'Фэнтези','Азбука',384,'9785171000064',null,0,null,'#e4e7d6','Сборник рассказов о первых странствиях Геральта из Ривии. В этом демонстрационном издании отличаются год, издательство и объём.']
].map(([id,title,author,year,genre,publisher,pages,isbn,rating,votes,cover,tint,description]) =>
  ({id,title,author,year,genre,publisher,pages,isbn,rating,votes,cover,tint,description,language:'Русский'}));
const fragment = location.hash.slice(1);
const params = new URLSearchParams(document.querySelector('#grid') && fragment.includes('=') ? fragment : location.search);
const $ = selector => document.querySelector(selector);
const searchInput = $('.search input');
searchInput.value = params.get('q') || '';
const header = searchInput.form.parentElement;
const headerNav = header.querySelector('nav');
const headerAccount = header.querySelector('.account');
const stackedSearch = matchMedia('(max-width: 1040px)');
const stackedNav = matchMedia('(max-width: 700px)');
function arrangeHeader() {
  const next = stackedNav.matches ? headerNav : stackedSearch.matches ? searchInput.form : null;
  if (headerAccount.nextElementSibling === next) return;
  const active = document.activeElement;
  header.insertBefore(headerAccount, next);
  if (headerAccount.contains(active)) active.focus({preventScroll:true});
}
stackedSearch.addEventListener('change', arrangeHeader);
stackedNav.addEventListener('change', arrangeHeader);
arrangeHeader();
$('.skip').addEventListener('click', event => {
  event.preventDefault();
  const main = $('#main');
  main.focus({preventScroll:true});
  main.scrollIntoView();
});
function plate(b) {
  const visual = b.cover ? '<img src="../Concepts/book-covers/'+b.cover+'.png" alt="">' :
    '<div class="missing"><img src="../Concepts/logos/marks/shelf.png" alt=""><span>Без обложки</span></div>';
  return '<div class="plate" style="--tint:'+b.tint+'">'+visual+'</div>';
}
function score(b, unrated = 'Пока нет оценок') {
  return b.rating ? '<span class="rating">★ '+b.rating.toFixed(1).replace('.',',')+'</span>' : unrated;
}
const basketIcon = '<img class="action-icon" src="../Concepts/icons/shopping-basket.svg" alt="">';
const libraryIcon = '<img class="action-icon" src="../Concepts/logos/marks/shelf.png" alt="">';
const dialog = $('dialog');
function showSignIn(title) {
  dialog.querySelector('h2').textContent = title;
  dialog.showModal();
}
document.addEventListener('click',event=>{
  const button = event.target.closest('[data-action]');
  if (button) showSignIn(button.dataset.action);
});
dialog.querySelector('button').onclick = ()=>dialog.close();
if ($('#book')) {
  const ratingDemo = params.get('ratingDemo') === 'read';
  const b = params.has('id') ? editions.find(x=>x.id===params.get('id')) : editions[0];
  if (!b) $('#book').textContent = 'Издание не найдено.';
  else {
    document.title = b.title+' · Everreads';
    const specs = [['ISBN',b.isbn],['Издательство',b.publisher],['Год издания',b.year],['Язык',b.language],['Объём',b.pages+' стр.'],['Жанр',b.genre],['Формат','Электронное издание']];
    const stars = [1, 2, 3, 4, 5];
    $('#book').innerHTML = `<div class="book-layout">
      ${plate(b)}
      <div class="info">
        <div class="meta">${b.genre} · ${b.year}</div>
        <h1>${b.title}</h1>
        <div class="author">${b.author}</div>
        <div class="book-ratings">
          <p id="public-rating" role="img"><span class="average-star" aria-hidden="true">★</span><strong></strong><small></small></p>
          <div class="personal-rating">
            <div class="rating-stars" role="radiogroup" aria-label="Моя оценка">
              ${stars.map(star => `<div class="rating-cell">
                <span class="star-glyph" aria-hidden="true">★</span>
                ${[star - 0.5, star].map(value => `<label class="rating-half">
                  <input type="radio" name="my-rating" value="${value}" aria-label="${String(value).replace('.', ',')} из 5">
                </label>`).join('')}
              </div>`).join('')}
            </div>
            ${ratingDemo ? '<button type="button" id="remove-rating" aria-label="Убрать оценку" title="Убрать оценку" hidden>×</button>' : ''}
          </div>
        </div>
        <div class="actions">
          <button class="primary" data-action="Добавить в библиотеку">${libraryIcon}Добавить в библиотеку</button>
          <button class="secondary" data-action="Добавить в корзину">${basketIcon}В корзину</button>
        </div>
        <section><h2>Аннотация</h2><p>${b.description}</p></section>
        <section><h2>Об издании</h2><dl>${specs.map(([name, value]) => `<dt>${name}</dt><dd>${value}</dd>`).join('')}</dl></section>
      </div>
    </div>`;

    const picker = $('.rating-stars');
    const cells = [...picker.querySelectorAll('.rating-cell')];
    const publicRating = $('#public-rating');
    let selected = 0;

    function paintStars(value) {
      cells.forEach((cell, index) => {
        const fraction = Math.max(0, Math.min(1, value - index));
        cell.style.setProperty('--fill', (fraction * 100) + '%');
      });
    }
    function refreshRating() {
      const votes = b.votes + Number(selected > 0);
      // The demo fixtures provide a rounded average rather than individual votes.
      const total = Math.round(b.rating * b.votes * 2) / 2 + selected;
      const average = votes ? (Math.round(total * 10 / votes) / 10).toFixed(1).replace('.', ',') : '—';
      publicRating.querySelector('strong').textContent = average;
      publicRating.querySelector('small').textContent = '(' + votes + ')';
      publicRating.ariaLabel = votes ? 'Средняя оценка ' + average + ' из 5. Оценок: ' + votes : 'Пока нет оценок';
      publicRating.title = publicRating.ariaLabel;
      paintStars(selected);
    }
    picker.addEventListener('pointerover', event => {
      if (event.pointerType === 'touch') return;
      const input = event.target.closest('.rating-half')?.querySelector('input');
      if (input) paintStars(Number(input.value));
    });
    picker.addEventListener('pointerleave', () => paintStars(selected));
    picker.addEventListener('click', event => {
      if (!event.target.matches('input') || ratingDemo) return;
      event.preventDefault();
      paintStars(selected);
      showSignIn('Войдите, чтобы поставить оценку');
    });
    picker.addEventListener('change', event => {
      if (!ratingDemo) return;
      selected = Number(event.target.value);
      $('#remove-rating').hidden = false;
      refreshRating();
    });
    if (ratingDemo) $('#remove-rating').onclick = () => {
      picker.querySelector(':checked').checked = false;
      selected = 0;
      picker.querySelector('input').focus();
      $('#remove-rating').hidden = true;
      refreshRating();
    };
    refreshRating();
  }
} else {
  const form = $('#filters');
  const facets = {genre:'Жанр',author:'Автор',year:'Год издания',language:'Язык',publisher:'Издательство',isbn:'ISBN'};
  for (const [key,label] of Object.entries(facets)) {
    const group = document.createElement('details');
    group.open = key==='genre' || params.has(key) || (key==='year' && (params.has('from') || params.has('to')));
    group.innerHTML = '<summary>'+label+'</summary>';
    if (key==='year') group.innerHTML += `
      <label>От<input name="from" type="number" aria-label="Год от" aria-describedby="year-error"></label>
      <label>До<input name="to" type="number" aria-label="Год до" aria-describedby="year-error"></label>
      <p id="year-error" class="field-error" role="status"></p>`;
    else if (key==='isbn') group.innerHTML += '<input name="isbn" aria-label="ISBN" placeholder="Введите ISBN">';
    else for (const value of [...new Set(editions.map(b=>b[key]))].sort((a,b)=>a.localeCompare(b,'ru'))) {
      group.innerHTML += '<label><input type="checkbox" name="'+key+'" value="'+value+'">'+value+'</label>';
    }
    form.append(group);
  }
  for (const el of form.elements) {
    if (el.type==='checkbox') el.checked=params.getAll(el.name).includes(el.value);
    else el.value=params.get(el.name)||'';
  }
  const sort = $('#sort');
  for (const [value,label] of Object.entries({ratingDesc:'Рейтинг ↓',ratingAsc:'Рейтинг ↑',titleAsc:'Название А–Я',titleDesc:'Название Я–А',yearDesc:'Сначала новые',yearAsc:'Сначала ранние'})) sort.add(new Option(label,value));
  sort.value=params.get('sort') || (searchInput.value?'titleAsc':'ratingDesc');
  let query = searchInput.value.trim();
  const resultsHeading = $('.toolbar h2');
  const yearFrom = form.elements.from;
  const yearTo = form.elements.to;
  const yearError = $('#year-error');
  let appliedFrom = '';
  let appliedTo = '';
  function render() {
    const state = new URLSearchParams(new FormData(form));
    for (const [key,value] of [...state]) if (!value) state.delete(key);

    const invalidRange = yearFrom.valueAsNumber > yearTo.valueAsNumber;
    yearFrom.setAttribute('aria-invalid', String(invalidRange));
    yearTo.setAttribute('aria-invalid', String(invalidRange));
    const errorMessage = invalidRange ? 'Начальный год должен быть не позже конечного.' : '';
    if (yearError.textContent !== errorMessage) yearError.textContent = errorMessage;
    if (!invalidRange) {
      appliedFrom = yearFrom.value;
      appliedTo = yearTo.value;
    }
    for (const [key, value] of [['from', appliedFrom], ['to', appliedTo]]) {
      if (value) state.set(key, value); else state.delete(key);
    }

    const chips = $('#chips');
    chips.replaceChildren();
    for (const [key,value] of state) {
      const button = document.createElement('button');
      button.textContent=({from:'От ',to:'До ',isbn:'ISBN '}[key]||'')+value+' ×';
      button.setAttribute('aria-label','Снять фильтр '+button.textContent.slice(0,-2));
      button.onclick=()=>{
        const index = [...chips.children].indexOf(button);
        const el = [...form.elements].find(el => el.name === key && (el.type !== 'checkbox' || el.value === value));
        if (el.type==='checkbox') el.checked=false; else el.value='';
        render();
        const nextFocus = chips.children[index] ?? chips.lastElementChild ?? resultsHeading;
        nextFocus.focus();
      };
      chips.append(button);
    }
    const words=query.toLocaleLowerCase('ru').split(/\s+/);
    const books=editions.filter(b=>{
      const fields=(b.title+' '+b.author+' '+b.isbn).toLocaleLowerCase('ru');
      return words.every(w=>fields.includes(w)) && ['genre','author','publisher','language'].every(k=>!state.has(k)||state.getAll(k).includes(b[k])) &&
        (!state.has('from')||b.year>=Number(state.get('from'))) && (!state.has('to')||b.year<=Number(state.get('to'))) &&
        (!state.has('isbn')||b.isbn.includes(state.get('isbn').replace(/[-\s]/g,'')));
    });
    const order=sort.value, direction=order.endsWith('Desc')?-1:1;
    books.sort((a,b)=>{
      const title=a.title.localeCompare(b.title,'ru');
      if(order.startsWith('rating')) return Number(!a.rating)-Number(!b.rating)||direction*(a.rating-b.rating)||title;
      return order.startsWith('year') ? direction*(a.year-b.year)||title : direction*title;
    });
    const hasFilters = state.size > 0;
    if(query) state.set('q',query);
    state.set('sort',order);
    // Hash keeps filter state available when the prototype is opened via file://.
    location.replace('#'+state.toString());
    resultsHeading.textContent=query?'Результаты поиска':'Все издания';
    $('#count').textContent='Найдено: '+books.length;
    $('#grid').innerHTML=books.map(b=>{
      const target=new URLSearchParams(state);target.set('id',b.id);
      const href = 'edition.html?' + target;
      return `<article class="card">
        <a class="book-link" href="${href}" title="${b.title}">
          ${plate(b)}
          <h3>${b.title}</h3>
        </a>
        <p class="byline">${b.author}</p>
        <p class="card-year">${b.year}</p>
        <div class="card-actions">
          <div class="purchase-row">
            <span class="card-score">${score(b, 'Нет оценок')}</span>
            <button class="buy" data-action="Добавить в корзину" title="Добавить в корзину" aria-label="Купить — добавить в корзину: ${b.title}, ${b.year}">${basketIcon}Купить</button>
          </div>
          <button class="add" data-action="Добавить в библиотеку" title="Добавить в библиотеку" aria-label="Добавить в библиотеку: ${b.title}, ${b.year}">${libraryIcon}Добавить</button>
        </div>
      </article>`;

    }).join('') || `<section class="catalog-empty">
      <h3>Издания не найдены</h3>
      <p>${hasFilters ? 'Измените запрос или снимите фильтры.' : 'Попробуйте другое название, имя автора или ISBN.'}</p>
      <div class="actions" aria-describedby="empty-auth">
        <button class="secondary" data-action="Запросить добавление по ISBN">Запросить по ISBN</button>
        <button class="secondary" data-action="Добавить книгу вручную">Добавить книгу вручную</button>
      </div>
      <p id="empty-auth">Для этих действий нужен вход в аккаунт.</p>
    </section>`;
  }
  form.oninput=render; form.onsubmit=e=>e.preventDefault();sort.onchange=render;
  $('.search').onsubmit=e=>{e.preventDefault();query=searchInput.value.trim();sort.value=query?'titleAsc':'ratingDesc';render()};
  $('#clear').onclick=()=>{form.reset();render()};
  $('.mobileFilters').onclick=e=>{const b=e.currentTarget;b.setAttribute('aria-expanded',String(b.getAttribute('aria-expanded')!=='true'))};
  render();
}

