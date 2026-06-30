# Деплой CADRE на свой домен

Рекомендуемая связка: **GitHub Pages + свой домен**. Причина — деплой происходит по `git push`, а значит автопостинг (см. AUTOPOST.md) сводится к «сгенерировать → закоммитить → запушить». Альтернатива (Netlify) — в конце.

---

## Часть 1. Репозиторий

```bash
cd cannes-press-blog
git init
git add -A
git commit -m "CADRE: initial publication"
```

Создай репозиторий на GitHub (можно приватным позже, но для Pages нужен доступ; на бесплатном тарифе Pages работает и с публичным):

```bash
gh repo create cadre-journal --public --source=. --remote=origin --push
# либо вручную: git remote add origin https://github.com/USER/cadre-journal.git && git push -u origin main
```

---

## Часть 2. Включить GitHub Pages

1. Репозиторий → **Settings → Pages**.
2. **Source:** `Deploy from a branch`.
3. **Branch:** `main`, папка `/ (root)` → Save.
4. Через ~1 минуту сайт живёт на `https://USER.github.io/cadre-journal/`.

> Сайт уже использует относительные ссылки, поэтому работает и в подкаталоге, и на своём домене без правок.

---

## Часть 3. Подключить домен

### 3.1 Купить домен
Любой регистратор (Namecheap, Cloudflare, Gandi, reg.ru). Хорошо смотрятся `.com`, `.press`, `.media`, `.fr`. Пример: `cadre-journal.com`.

### 3.2 Указать домен в репозитории
Создай файл `CNAME` в корне (без расширения) с одной строкой — твой домен:

```bash
echo "cadre-journal.com" > CNAME
git add CNAME && git commit -m "Add custom domain" && git push
```

В **Settings → Pages → Custom domain** впиши тот же домен → Save.

### 3.3 DNS-записи у регистратора

**Apex-домен (cadre-journal.com)** — четыре A-записи на IP GitHub Pages:

| Тип | Имя | Значение |
|-----|-----|----------|
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |

(желательно ещё AAAA для IPv6: `2606:50c0:8000::153`, `...8001::153`, `...8002::153`, `...8003::153`)

**www-поддомен** — CNAME:

| Тип | Имя | Значение |
|-----|-----|----------|
| CNAME | www | USER.github.io |

### 3.4 Включить HTTPS
DNS обновляется от 10 минут до нескольких часов. Когда подтянется — в **Settings → Pages** поставь галку **Enforce HTTPS**. Готово: `https://cadre-journal.com`.

---

## Часть 4. Почта на домене

Для аккредитаций нужен адрес на домене (`editor@`, `press@`).
- Дёшево/просто: **Zoho Mail** (есть бесплатный тариф), **Yandex 360 для бизнеса**, **Migadu**, **Google Workspace** (платно).
- Заводишь MX-записи по инструкции провайдера → создаёшь `editor@cadre-journal.com` и `press@cadre-journal.com`.
- Обнови адреса в `about.html` и `contact.html`.

---

## Часть 5. Финальный чек после деплоя
- [ ] Сайт открывается по `https://домен`
- [ ] HTTPS включён (замок в браузере)
- [ ] В `about.html`/`contact.html` заменены `[ВАШЕ ИМЯ]` и почты
- [ ] Заведены соцсети, ссылки вставлены в `contact.html`
- [ ] Подключена аналитика (см. ниже)
- [ ] RSS открывается: `https://домен/rss.xml`

### Аналитика (нужна будет для заявки — «размер аудитории»)
Самое простое — **Plausible** или **Cloudflare Web Analytics** (без куки-баннеров). Вставь их `<script>` перед `</head>` в каждый HTML (или добавь один общий include). Google Analytics тоже подойдёт.

---

## Альтернатива: Netlify (без Git, если не хочешь возиться)
1. app.netlify.com → **Add new site → Deploy manually** → перетащи папку.
2. **Domain settings → Add custom domain** → следуй инструкции (обычно CNAME на `*.netlify.app` или их nameservers).
3. HTTPS включается автоматически.

⚠️ Минус для автопостинга: ручной деплой придётся повторять. Для автопубликации лучше связать Netlify с GitHub-репозиторием (Netlify → Import from Git) — тогда `git push` тоже триггерит деплой, как в Pages.
