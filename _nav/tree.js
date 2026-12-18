/*
 * Дерево сторінок репо — єдине джерело для бокового меню.
 *
 * Правила:
 * — тут лише сторінки, які вже існують;
 * — гілку (вузол без href) додавай разом з її першою сторінкою;
 * — href пишеться відносно кореня репо, без "./" і "/" на початку;
 * — вкладені сторінки (стани екрана тощо) — у children сторінки.
 *
 * Формат вузла:
 *   { title: "Назва", href: "шлях/до/page.html", children: [ ... ] }  // сторінка
 *   { title: "Гілка", children: [ ... ] }                              // гілка
 */
window.KC_NAV_TREE = [
  { title: "Kid Chart — старт", href: "index.html" },
  { title: "Ресерч", children: [
    { title: "Ресерч: конкуренти, бенчмарк, патерни", href: "research/research.html" }
  ] },
  { title: "Персони", children: [
    { title: "Персони, jobs і JTBD-матриця", href: "personas.html" }
  ] },
  { title: "Архітектура", children: [
    { title: "Сутності, екрани, навігація і flows", href: "architecture.html" }
  ] },
  { title: "Структура", children: [
    { title: "Знімок IA: sitemap, flows, трасування", href: "ia.html" }
  ] }
];
