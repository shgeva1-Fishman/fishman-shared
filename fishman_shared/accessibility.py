"""
הצהרת נגישות (משותף לכל הדשבורדים).

לפי:
- חוק שוויון זכויות לאנשים עם מוגבלות, התשנ"ח-1998 (סעיף 19)
- תקנות שוויון זכויות לאנשים עם מוגבלות (התאמות נגישות לשירות), התשע"ג-2013
- תקן ישראלי 5568 (WCAG 2.0 AA)

המודול חושף שלוש פונקציות:
- show_accessibility_dialog() — מודאל עם ההצהרה (לסיידבר)
- render_accessibility_link()   — קישור קטן (למסך התחברות)
- inject_accessibility_widget() — widget צף לשליטה בנגישות

DASHBOARD_DISPLAY_NAME הוא משתנה מודול. כל פרויקט מעדכן אותו ל-app.py:
    from fishman_shared import accessibility
    accessibility.DASHBOARD_DISPLAY_NAME = "דשבורד חינוך"
"""
import streamlit as st


# === שם הדשבורד לתצוגה (יוגדר ע"י הפרויקט הקורא) ===
DASHBOARD_DISPLAY_NAME = "דשבורד"


# === פרטי רכז נגישות ===
COORDINATOR_NAME = "שמואל גבע"
COORDINATOR_PHONE = "052-6862686"
COORDINATOR_EMAIL = "shgeva1@fishmancpa.co.il"
STATEMENT_LAST_UPDATED = "31/05/2026"


def _statement_markdown() -> str:
    """תוכן ההצהרה המלא — מרכז הגדרה אחת לשני המקומות (מודאל + מסך נוח)."""
    return f"""
### ♿ הצהרת נגישות — {DASHBOARD_DISPLAY_NAME}

חברת **רון פישמן ושות' רואי חשבון** רואה בנגישות האפליקציה ערך עליון,
ופועלת לאפשר לכל אדם להשתמש במערכת — ללא קשר ליכולות פיזיות,
חושיות או קוגניטיביות.

האפליקציה מותאמת ברמה **AA לפי WCAG 2.0** (תקן ישראלי 5568).

#### ✅ התאמות נגישות שבוצעו
- ניווט מקלדת מלא בין כל הרכיבים
- תוויות תיאוריות בעברית לכל הוידג'טים
- ניגודיות צבעים העונה על דרישות התקן (4.5:1 לטקסט רגיל)
- תמיכה בקוראי מסך (NVDA, JAWS)
- אזהרה לפני ניתוק אוטומטי עקב חוסר פעילות
- כפתור נגישות צף עם אפשרויות התאמה אישית
  (הגדלת טקסט, שחור-לבן, הדגשת קישורים, עצור אנימציות)
- מבנה כותרות היררכי נכון (h1 → h2 → h3)
- focus indicators ברורים בכל אלמנט אינטראקטיבי
- שפה מוגדרת ב-HTML כעברית (`lang="he"`)
- כיוון טקסט מימין לשמאל (RTL)

#### ⚠️ רכיבים שעדיין לא נגישים במלואם
- **קבצי PDF המיוצאים** אינם מתויגים באופן מלא (untagged PDF).
  לקבלת קובץ נגיש, ניתן להוריד את אותו דוח גם בפורמט **Excel**
  המתויג נכון (header rows, alt text ללוגו).
- חלק מהטבלאות מוטמעות ב-iframe לצורך גלילה — קוראי מסך
  מסוימים עשויים להציג את התוכן בצורה שונה.

#### 📞 פנייה בנושאי נגישות
נתקלת בבעיה? יש הצעת שיפור? אנו מזמינים אותך לפנות אלינו:

| | |
|---|---|
| **רכז נגישות** | {COORDINATOR_NAME} |
| **טלפון** | {COORDINATOR_PHONE} |
| **דוא"ל** | [{COORDINATOR_EMAIL}](mailto:{COORDINATOR_EMAIL}) |

נשתדל להשיב לכל פנייה בהקדם האפשרי, ולא יאוחר מ-30 ימים.

#### 📋 מסגרת חוקית
ההצהרה ניתנת לפי:
- חוק שוויון זכויות לאנשים עם מוגבלות, התשנ"ח-1998
- תקנות שוויון זכויות לאנשים עם מוגבלות (התאמות נגישות לשירות), התשע"ג-2013
- תקן ישראלי 5568 (WCAG 2.0 AA)

---

**עדכון אחרון:** {STATEMENT_LAST_UPDATED}
"""


@st.dialog("♿ הצהרת נגישות", width="large")
def show_accessibility_dialog():
    """מודאל עם הצהרת נגישות מלאה — נפתח בלחיצה על כפתור בסיידבר."""
    st.markdown(_statement_markdown())


def render_accessibility_link(button_key: str = "accessibility_btn"):
    """כפתור-קישור שפותח את ההצהרה. שימוש בסיידבר ובמסך התחברות."""
    if st.button("♿ הצהרת נגישות", key=button_key,
                  use_container_width=True,
                  help="פנייה לרכז נגישות, רמת ההתאמה, וקובץ ההצהרה"):
        show_accessibility_dialog()


def inject_accessibility_widget():
    """מזריק widget נגישות צף — כפתור עגול בפינה תחתונה־שמאלית.

    ארכיטקטורה (יציבה בפני Streamlit reruns):
      • כל הפונקציות הקריטיות נשמרות על window.parent — closures לא מתות
      • Event delegation על parent.document (לא על הכפתור עצמו)
      • applySettings() נקרא בכל ריקור — מעדכן תצוגה

    אפשרויות (פשוטות ויציבות):
      • הגדלת/הקטנת טקסט (70% — 160%)
      • שחור-לבן (filter על .stApp)
      • הדגשת קישורים (CSS על <a>)
      • עצור אנימציות (CSS על *)
      • איפוס
    """
    import streamlit.components.v1 as components

    components.html("""
    <script>
    (function() {
        let doc, win;
        try {
            doc = window.parent.document;
            win = window.parent;
        } catch(_e) { return; }

        // ---------- Persistent state + functions on parent window ----------
        // הצמדת ההגדרות והפונקציות ל-win מבטיחה שהן שורדות iframe re-renders
        const KEY = 'a11y_settings_v1';
        const DEFAULTS = {
            fontScale: 1.0,
            grayscale: false,
            highlightLinks: false,
            stopAnimations: false,
        };

        if (!win.__a11ySettings) {
            try {
                const saved = win.localStorage.getItem(KEY);
                win.__a11ySettings = saved
                    ? Object.assign({}, DEFAULTS, JSON.parse(saved))
                    : Object.assign({}, DEFAULTS);
            } catch(_e) {
                win.__a11ySettings = Object.assign({}, DEFAULTS);
            }
        }

        // ----- Globals on parent window — לא יושפעו מ-iframe destruction -----
        win.__a11ySave = function() {
            try { win.localStorage.setItem(KEY, JSON.stringify(win.__a11ySettings)); } catch(_e) {}
        };

        win.__a11yEnsureStyle = function(id, css) {
            const d = win.document;
            let el = d.getElementById(id);
            if (css) {
                if (!el) {
                    el = d.createElement('style');
                    el.id = id;
                    d.head.appendChild(el);
                }
                el.textContent = css;
            } else if (el) {
                el.remove();
            }
        };

        win.__a11yApply = function() {
            const s = win.__a11ySettings;
            const d = win.document;
            const html = d.documentElement;
            const body = d.body;

            html.style.fontSize = (s.fontScale * 100) + '%';

            // ניקוי inline filter ישן (מגרסה קודמת של ה-widget)
            if (body && body.style.filter) body.style.filter = '';

            // שחור-לבן בלבד (לא ניגודיות, לפי בקשת המשתמש)
            win.__a11yEnsureStyle('a11y-filter-style', s.grayscale ? `
                .stApp, .stApp > div, [data-testid="stAppViewContainer"] {
                    filter: grayscale(100%) !important;
                }
                #a11y-widget-btn, #a11y-widget-menu, #a11y-widget-menu * {
                    filter: none !important;
                }
            ` : '');

            win.__a11yEnsureStyle('a11y-link-style', s.highlightLinks ? `
                a, a * {
                    text-decoration: underline !important;
                    font-weight: 700 !important;
                    background: yellow !important;
                    color: #0000ee !important;
                }
            ` : '');

            win.__a11yEnsureStyle('a11y-anim-style', s.stopAnimations ? `
                *, *::before, *::after {
                    animation-duration: 0.01ms !important;
                    animation-iteration-count: 1 !important;
                    transition-duration: 0.01ms !important;
                    scroll-behavior: auto !important;
                }
            ` : '');

            // Update visual state of menu options
            d.querySelectorAll('.a11y-option[data-key]').forEach(b => {
                b.classList.toggle('active', s[b.dataset.key] === true);
            });
            const lbl = d.getElementById('a11y-fs-label');
            if (lbl) lbl.textContent = Math.round(s.fontScale * 100) + '%';
        };

        // ---------- One-time setup (DOM + listeners on parent doc) ----------
        if (!win.__a11yInitialized) {
            win.__a11yInitialized = true;

            // ---- Style block ----
            const style = doc.createElement('style');
            style.id = 'a11y-widget-style';
            style.textContent = `
                #a11y-widget-btn {
                    position: fixed;
                    bottom: 20px;
                    left: 20px;
                    width: 56px;
                    height: 56px;
                    border-radius: 50%;
                    background: #1f3a68;
                    color: white;
                    border: 3px solid white;
                    box-shadow: 0 4px 14px rgba(0,0,0,0.35);
                    cursor: pointer;
                    font-size: 30px;
                    line-height: 1;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 2147483647;
                    transition: transform 0.2s, background 0.2s;
                    font-family: 'Segoe UI', Arial, sans-serif;
                }
                #a11y-widget-btn:hover { transform: scale(1.07); background: #2d4a78; }
                #a11y-widget-btn:focus-visible { outline: 3px solid #ff8c00; outline-offset: 3px; }
                #a11y-widget-menu {
                    position: fixed;
                    bottom: 90px;
                    left: 20px;
                    width: 290px;
                    background: white;
                    border: 2px solid #1f3a68;
                    border-radius: 12px;
                    box-shadow: 0 8px 32px rgba(0,0,0,0.28);
                    padding: 16px;
                    z-index: 2147483646;
                    direction: rtl;
                    font-family: 'Segoe UI', Arial, sans-serif;
                    display: none;
                    max-height: 80vh;
                    overflow-y: auto;
                }
                #a11y-widget-menu.open { display: block; }
                #a11y-widget-menu h3 {
                    margin: 0 0 12px 0;
                    color: #1f3a68;
                    font-size: 16px;
                    font-weight: 700;
                    text-align: center;
                    border-bottom: 1px solid #e0e0e0;
                    padding-bottom: 8px;
                }
                .a11y-option {
                    width: 100%;
                    padding: 10px 12px;
                    margin: 5px 0;
                    background: #f0f2f6;
                    border: 1px solid #d0d0d0;
                    border-radius: 8px;
                    text-align: right;
                    cursor: pointer;
                    font-size: 14px;
                    color: #333;
                    font-family: inherit;
                    box-sizing: border-box;
                    transition: background 0.15s;
                }
                .a11y-option:hover { background: #e0e6f0; }
                .a11y-option.active {
                    background: #1f3a68;
                    color: white;
                    border-color: #1f3a68;
                    font-weight: 600;
                }
                .a11y-option:focus-visible { outline: 3px solid #ff8c00; outline-offset: 1px; }
                #a11y-fontsize-row {
                    display: flex;
                    align-items: center;
                    gap: 6px;
                    margin: 5px 0;
                }
                #a11y-fontsize-row .a11y-option { margin: 0; }
                #a11y-fs-minus, #a11y-fs-plus {
                    flex: 0 0 44px;
                    font-size: 20px;
                    font-weight: bold;
                    text-align: center;
                    padding: 8px 0;
                }
                #a11y-fs-label-wrap {
                    flex: 1;
                    text-align: center;
                    font-size: 13px;
                    color: #1f3a68;
                    font-weight: 600;
                }
                #a11y-reset {
                    background: #ffe8e8 !important;
                    color: #b30000 !important;
                    border-color: #ffa0a0 !important;
                    margin-top: 12px !important;
                    font-weight: 700 !important;
                    text-align: center !important;
                }
                #a11y-reset:hover { background: #ffd0d0 !important; }
            `;
            doc.head.appendChild(style);

            // ---- Button ----
            const btn = doc.createElement('button');
            btn.id = 'a11y-widget-btn';
            btn.innerHTML = '♿';
            btn.setAttribute('aria-label', 'תפריט נגישות — פתח/סגור');
            btn.setAttribute('title', 'תפריט נגישות');
            btn.setAttribute('aria-expanded', 'false');
            btn.setAttribute('aria-controls', 'a11y-widget-menu');
            btn.setAttribute('type', 'button');
            doc.body.appendChild(btn);

            // ---- Menu (ללא ניגודיות גבוהה וללא גופן קריא) ----
            const menu = doc.createElement('div');
            menu.id = 'a11y-widget-menu';
            menu.setAttribute('role', 'dialog');
            menu.setAttribute('aria-label', 'אפשרויות נגישות');
            menu.innerHTML = `
                <h3>♿ אפשרויות נגישות</h3>
                <div id="a11y-fontsize-row">
                    <button class="a11y-option" id="a11y-fs-minus" type="button" aria-label="הקטן טקסט">−</button>
                    <span id="a11y-fs-label-wrap">גודל: <span id="a11y-fs-label">100%</span></span>
                    <button class="a11y-option" id="a11y-fs-plus" type="button" aria-label="הגדל טקסט">+</button>
                </div>
                <button class="a11y-option" type="button" data-key="grayscale">⚫ שחור-לבן</button>
                <button class="a11y-option" type="button" data-key="highlightLinks">🔗 הדגש קישורים</button>
                <button class="a11y-option" type="button" data-key="stopAnimations">⏸ עצור אנימציות</button>
                <button class="a11y-option" id="a11y-reset" type="button">🔄 איפוס הכל</button>
            `;
            doc.body.appendChild(menu);

            // ---- Single delegated click handler — using globals on win ----
            // הקריאות ל-win.__a11y* בטוחות גם אם ה-iframe המקורי נהרס
            doc.addEventListener('click', (e) => {
                const w = window.parent;  // re-fetch each time — בטוח
                const d = w.document;
                const settings = w.__a11ySettings;
                if (!settings) return;

                // 1) קליק על הכפתור — פתח/סגור תפריט
                if (e.target.closest('#a11y-widget-btn')) {
                    e.stopPropagation();
                    const m = d.getElementById('a11y-widget-menu');
                    const b = d.getElementById('a11y-widget-btn');
                    const opened = m.classList.toggle('open');
                    b.setAttribute('aria-expanded', opened ? 'true' : 'false');
                    return;
                }

                // 2) קליק על אופציה בתפריט
                const opt = e.target.closest('.a11y-option');
                if (opt && opt.closest('#a11y-widget-menu')) {
                    e.stopPropagation();
                    if (opt.id === 'a11y-fs-minus') {
                        settings.fontScale = Math.max(0.7, +(settings.fontScale - 0.1).toFixed(2));
                    } else if (opt.id === 'a11y-fs-plus') {
                        settings.fontScale = Math.min(1.6, +(settings.fontScale + 0.1).toFixed(2));
                    } else if (opt.id === 'a11y-reset') {
                        Object.assign(settings, {
                            fontScale: 1.0,
                            grayscale: false,
                            highlightLinks: false,
                            stopAnimations: false,
                        });
                    } else if (opt.dataset.key) {
                        settings[opt.dataset.key] = !settings[opt.dataset.key];
                    }
                    if (w.__a11ySave) w.__a11ySave();
                    if (w.__a11yApply) w.__a11yApply();
                    return;
                }

                // 3) קליק בכל מקום אחר — סגור תפריט אם פתוח
                const m = d.getElementById('a11y-widget-menu');
                const b = d.getElementById('a11y-widget-btn');
                if (m && b && m.classList.contains('open')) {
                    m.classList.remove('open');
                    b.setAttribute('aria-expanded', 'false');
                }
            }, true);  // capture phase

            // ---- Escape closes menu ----
            doc.addEventListener('keydown', (e) => {
                if (e.key === 'Escape') {
                    const m = window.parent.document.getElementById('a11y-widget-menu');
                    const b = window.parent.document.getElementById('a11y-widget-btn');
                    if (m && b && m.classList.contains('open')) {
                        m.classList.remove('open');
                        b.setAttribute('aria-expanded', 'false');
                        b.focus();
                    }
                }
            });
        }

        // ניקוי הגדרות שכבר לא קיימות באופציות (מגרסאות קודמות)
        delete win.__a11ySettings.highContrast;
        delete win.__a11ySettings.readableFont;

        // הסרת CSS-ים שכבר לא רלוונטיים
        const oldStyles = ['a11y-font-style'];
        oldStyles.forEach(id => {
            const el = win.document.getElementById(id);
            if (el) el.remove();
        });

        // Apply settings on every render
        if (win.__a11yApply) win.__a11yApply();
    })();
    </script>
    """, height=0)
