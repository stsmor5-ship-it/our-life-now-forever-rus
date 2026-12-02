## Русификация (Game Russificator).
## Чтобы вернуть оригинал — «Откатить» в программе или удалите этот файл,
## russificator_tl.json и папку russificator.

init 999 python:
    import json as _ru_json

    def _ru_load():
        try:
            opener = getattr(renpy, "open_file", None) or renpy.file
            f = opener("russificator_tl.json")
            try:
                data = f.read()
            finally:
                f.close()
            if not isinstance(data, str):
                data = data.decode("utf-8")
            return _ru_json.loads(data)
        except Exception:
            return {}

    _ru_tl = _ru_load()
    _ru_meta = _ru_tl.pop(u"\u0000russificator", None) or {}
    _ru_prev_say = config.say_menu_text_filter

    # Русская реплика длиннее английской и может не влезть в окно диалога
    # (оно фиксированной высоты). Если английская помещалась, а русская нет —
    # шрифт реплики уменьшается тегом {size=-N} ровно настолько, чтобы влезла.
    def _ru_box():
        try:
            w = gui.dialogue_width
            h = gui.textbox_height - gui.dialogue_ypos
            if isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0:
                return w, h
        except Exception:
            pass
        return None

    def _ru_adv_say():
        try:
            node = renpy.game.script.lookup(renpy.game.context().current)
            if type(node).__name__ != "Say":
                return False
            who = getattr(node, "who", None)
            ch = getattr(store, who, None) if who else None
            return not isinstance(ch, NVLCharacter)
        except Exception:
            return False

    def _ru_height(s, w):
        return Text(s, style="say_dialogue").size(width=w)[1]

    def _ru_fit(orig, s):
        box = _ru_box()
        if box is None or not _ru_adv_say():
            return s
        w, h = box
        try:
            if _ru_height(s, w) <= h or _ru_height(orig, w) > h:
                return s
            base = style.say_dialogue.size or gui.text_size
            for k in range(1, 9):
                t = "{size=-%d}%s{/size}" % (int(round(base * 0.04 * k)), s)
                if _ru_height(t, w) <= h:
                    return t
            return t
        except Exception:
            return s

    # Alt+T — перевод / оригинал (интерфейс сразу, реплика — со следующей)
    _ru_on = [True]
    _ru_measure = [False]        # замер ширины английского оригинала — без перевода

    def _ru_toggle():
        _ru_on[0] = not _ru_on[0]
        try:
            renpy.notify(u"Перевод: вкл" if _ru_on[0] else u"Перевод: выкл (оригинал)")
        except Exception:
            pass
        renpy.restart_interaction()

    try:
        config.underlay.append(renpy.Keymap(alt_K_t=_ru_toggle))
    except Exception:
        pass

    # Журнал: строки, которые игра показала, а словаря для них нет (поиск текста их пропустил —
    # собраны кодом игры, лежат в необычном месте). Следующая русификация берёт их в словарь,
    # так любой пропуск закрывается после первой же игры. Пишется в папку игры, а если она
    # только для чтения — в папку сохранений.
    import collections as _ru_coll, io as _ru_io, os as _ru_os, re as _ru_re, time as _ru_time
    _ru_missed = _ru_coll.OrderedDict()
    _ru_jstate = _ru_coll.OrderedDict([("dirty", False), ("at", 0.0)])
    _ru_latin = _ru_re.compile(r"[A-Za-z]{2}")
    _ru_cyr = _ru_re.compile(u"[\u0400-\u04ff]")

    def _ru_journals():
        out = []
        try:
            out.append(_ru_os.path.join(config.gamedir, "russificator_missed.json"))
            if config.savedir:
                out.append(_ru_os.path.join(config.savedir, "russificator_missed.json"))
        except Exception:
            pass
        return out

    for _ru_p in _ru_journals():
        try:
            with _ru_io.open(_ru_p, encoding="utf-8") as _ru_f:
                for _ru_s in _ru_json.loads(_ru_f.read()).get("strings", []):
                    _ru_missed[_ru_s] = True
        except Exception:
            pass

    def _ru_miss(s):
        try:
            # название игры (заголовок окна) — имя продукта, его не переводим
            if s in (getattr(config, "name", None), getattr(config, "window_title", None)):
                return
            if (s not in _ru_missed and len(_ru_missed) < 20000 and len(s) < 4000
                    and _ru_latin.search(s) and not _ru_cyr.search(s)):
                _ru_missed[s] = True
                _ru_jstate["dirty"] = True
        except Exception:
            pass

    def _ru_flush(*args, **kwargs):
        try:
            now = _ru_time.time()
            if not _ru_jstate["dirty"] or now - _ru_jstate["at"] < 5:
                return
            _ru_jstate["dirty"], _ru_jstate["at"] = False, now
            data = _ru_json.dumps({"version": 1, "gamedir": config.gamedir, "strings": list(_ru_missed)})
            if not isinstance(data, type(u"")):
                data = data.decode("ascii")
            for p in _ru_journals():
                try:
                    with _ru_io.open(p, "w", encoding="utf-8") as f:
                        f.write(data)
                    return
                except Exception:
                    continue
        except Exception:
            pass

    try:
        config.interact_callbacks.append(_ru_flush)
    except Exception:
        pass

    def _ru_say(s):
        if _ru_prev_say is not None:
            s = _ru_prev_say(s)
        if not _ru_on[0]:
            return s
        t = _ru_tl.get(s, s)
        if t is not s:
            t = _ru_fit(s, t)
        else:
            _ru_miss(s)
        return t

    config.say_menu_text_filter = _ru_say

    # Текст экранов и _("…") переводит штатный переводчик строк Ren'Py: он видит строку
    # такой, как она записана в скрипте, — до подстановки [переменных], вместе с тегами
    # ({size=24}Name: [player_name]{/size}, {#quick_page}Quick) и до .format() у
    # шаблонов вроде _("Page {}"). config.replace_text ниже получает уже готовый текст
    # («Name: sdf», «Page 1»), разрезанный по тегам, — он ловит только остатки.
    try:
        _ru_stl = renpy.translation.StringTranslator
        _ru_prev_translate = _ru_stl.translate

        def _ru_translate(self, old):
            new = _ru_prev_translate(self, old)
            if new != old or not _ru_on[0] or _ru_measure[0]:
                return new
            t = _ru_tl.get(old)
            if t is None:
                _ru_miss(old)
                return new
            return t

        _ru_stl.translate = _ru_translate
    except Exception:
        pass

    # Кнопка или подпись, чей перевод длиннее оригинала (список — в словаре): если Ren'Py рисует
    # её шире, чем рисовал английский текст тем же стилем, надпись ужимается до ширины оригинала —
    # под неё в игре было место, а за ним может быть край экрана или соседняя кнопка.
    _ru_fitset = set(_ru_meta.get("fit", ()))
    _ru_strs = (type(""), type(u""))
    _ru_enw = _ru_coll.OrderedDict()

    def _ru_en_width(text, src, width, height):
        key = (src, id(text.style), int(width))
        w = _ru_enw.get(key)
        if w is None:
            _ru_measure[0] = True
            try:
                # Text(style=готовый стиль) даёт несобранный стиль — берём то, от чего зависит ширина
                st = text.style
                en = Text(src, substitute=False, font=st.font, size=st.size, bold=st.bold,
                          italic=st.italic, kerning=getattr(st, "kerning", 0) or 0).size(width, height)[0]
                # место под надпись обычно шире её самой: запас — четыре буквы этого шрифта или
                # четверть ширины; ужимается только то, что вылезает и за него
                w = max(en * 1.25, en + 4 * float(st.size or 0))
            finally:
                _ru_measure[0] = False
            _ru_enw[key] = w
            if len(_ru_enw) > 3000:
                _ru_enw.popitem(last=False)
        return w

    try:
        _ru_Text = renpy.text.text.Text
        _ru_prev_render = _ru_Text.render

        def _ru_render(self, width, height, st, at):
            rv = _ru_prev_render(self, width, height, st, at)
            try:
                if not _ru_fitset or not _ru_on[0] or _ru_measure[0]:
                    return rv
                # не isinstance(src, list): в скриптах Ren'Py list — это RevertableList
                src = getattr(self, "text_parameter", None)
                if src is None or isinstance(src, _ru_strs) or len(src) != 1:
                    return rv
                if not isinstance(src[0], _ru_strs) or src[0] not in _ru_fitset:
                    return rv
                room = _ru_en_width(self, src[0], width, height)
                if rv.width <= room:
                    return rv
                k = max(0.6, room / float(rv.width))
                inner = renpy.Render(rv.width, rv.height)
                inner.blit(rv, (0, 0))
                inner.zoom(k, k)
                out = renpy.Render(rv.width * k, rv.height * k)
                out.blit(inner, (0, 0))
                return out
            except Exception:
                return rv

        _ru_Text.render = _ru_render
    except Exception:
        pass

    if hasattr(config, "replace_text"):
        _ru_prev_replace = config.replace_text

        def _ru_replace(s):
            if _ru_prev_replace is not None:
                s = _ru_prev_replace(s)
            if not _ru_on[0] or _ru_measure[0]:
                return s
            return _ru_tl.get(s, s)

        config.replace_text = _ru_replace

    config.font_replacement_map[('AveriaSerif-Bold.ttf', False, False)] = ('russificator/AveriaSerif-Bold-ru.ttf', False, False)
    config.font_replacement_map[('AveriaSerif-Bold.ttf', False, True)] = ('russificator/AveriaSerif-Bold-ru.ttf', False, True)
    config.font_replacement_map[('AveriaSerif-Bold.ttf', True, False)] = ('russificator/AveriaSerif-Bold-ru.ttf', True, False)
    config.font_replacement_map[('AveriaSerif-Bold.ttf', True, True)] = ('russificator/AveriaSerif-Bold-ru.ttf', True, True)
    config.font_replacement_map[('AveriaSerif-BoldItalic.ttf', False, False)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', False, False)
    config.font_replacement_map[('AveriaSerif-BoldItalic.ttf', False, True)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', False, True)
    config.font_replacement_map[('AveriaSerif-BoldItalic.ttf', True, False)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', True, False)
    config.font_replacement_map[('AveriaSerif-BoldItalic.ttf', True, True)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', True, True)
    config.font_replacement_map[('AveriaSerif-Italic.ttf', False, False)] = ('russificator/AveriaSerif-Italic-ru.ttf', False, False)
    config.font_replacement_map[('AveriaSerif-Italic.ttf', False, True)] = ('russificator/AveriaSerif-Italic-ru.ttf', False, True)
    config.font_replacement_map[('AveriaSerif-Italic.ttf', True, False)] = ('russificator/AveriaSerif-Italic-ru.ttf', True, False)
    config.font_replacement_map[('AveriaSerif-Italic.ttf', True, True)] = ('russificator/AveriaSerif-Italic-ru.ttf', True, True)
    config.font_replacement_map[('AveriaSerif-Regular.ttf', False, False)] = ('russificator/AveriaSerif-Regular-ru.ttf', False, False)
    config.font_replacement_map[('AveriaSerif-Regular.ttf', False, True)] = ('russificator/AveriaSerif-Regular-ru.ttf', False, True)
    config.font_replacement_map[('AveriaSerif-Regular.ttf', True, False)] = ('russificator/AveriaSerif-Regular-ru.ttf', True, False)
    config.font_replacement_map[('AveriaSerif-Regular.ttf', True, True)] = ('russificator/AveriaSerif-Regular-ru.ttf', True, True)
    config.font_replacement_map[('Halogen.otf', False, False)] = ('russificator/Halogen-ru.ttf', False, False)
    config.font_replacement_map[('Halogen.otf', False, True)] = ('russificator/Halogen-ru.ttf', False, True)
    config.font_replacement_map[('Halogen.otf', True, False)] = ('russificator/Halogen-ru.ttf', True, False)
    config.font_replacement_map[('Halogen.otf', True, True)] = ('russificator/Halogen-ru.ttf', True, True)
    config.font_replacement_map[('OpenDyslexic-Bold.otf', False, False)] = ('russificator/OpenDyslexic-Bold-ru.ttf', False, False)
    config.font_replacement_map[('OpenDyslexic-Bold.otf', False, True)] = ('russificator/OpenDyslexic-Bold-ru.ttf', False, True)
    config.font_replacement_map[('OpenDyslexic-Bold.otf', True, False)] = ('russificator/OpenDyslexic-Bold-ru.ttf', True, False)
    config.font_replacement_map[('OpenDyslexic-Bold.otf', True, True)] = ('russificator/OpenDyslexic-Bold-ru.ttf', True, True)
    config.font_replacement_map[('OpenDyslexic-BoldItalic.otf', False, False)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', False, False)
    config.font_replacement_map[('OpenDyslexic-BoldItalic.otf', False, True)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', False, True)
    config.font_replacement_map[('OpenDyslexic-BoldItalic.otf', True, False)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', True, False)
    config.font_replacement_map[('OpenDyslexic-BoldItalic.otf', True, True)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', True, True)
    config.font_replacement_map[('OpenDyslexic-Italic.otf', False, False)] = ('russificator/OpenDyslexic-Italic-ru.ttf', False, False)
    config.font_replacement_map[('OpenDyslexic-Italic.otf', False, True)] = ('russificator/OpenDyslexic-Italic-ru.ttf', False, True)
    config.font_replacement_map[('OpenDyslexic-Italic.otf', True, False)] = ('russificator/OpenDyslexic-Italic-ru.ttf', True, False)
    config.font_replacement_map[('OpenDyslexic-Italic.otf', True, True)] = ('russificator/OpenDyslexic-Italic-ru.ttf', True, True)
    config.font_replacement_map[('OpenDyslexic-Regular.otf', False, False)] = ('russificator/OpenDyslexic-Regular-ru.ttf', False, False)
    config.font_replacement_map[('OpenDyslexic-Regular.otf', False, True)] = ('russificator/OpenDyslexic-Regular-ru.ttf', False, True)
    config.font_replacement_map[('OpenDyslexic-Regular.otf', True, False)] = ('russificator/OpenDyslexic-Regular-ru.ttf', True, False)
    config.font_replacement_map[('OpenDyslexic-Regular.otf', True, True)] = ('russificator/OpenDyslexic-Regular-ru.ttf', True, True)
    config.font_replacement_map[('Quicksand-Bold.ttf', False, False)] = ('russificator/Quicksand-Bold-ru.ttf', False, False)
    config.font_replacement_map[('Quicksand-Bold.ttf', False, True)] = ('russificator/Quicksand-Bold-ru.ttf', False, True)
    config.font_replacement_map[('Quicksand-Bold.ttf', True, False)] = ('russificator/Quicksand-Bold-ru.ttf', True, False)
    config.font_replacement_map[('Quicksand-Bold.ttf', True, True)] = ('russificator/Quicksand-Bold-ru.ttf', True, True)
    config.font_replacement_map[('Quicksand-Regular.ttf', False, False)] = ('russificator/Quicksand-Regular-ru.ttf', False, False)
    config.font_replacement_map[('Quicksand-Regular.ttf', False, True)] = ('russificator/Quicksand-Regular-ru.ttf', False, True)
    config.font_replacement_map[('Quicksand-Regular.ttf', True, False)] = ('russificator/Quicksand-Regular-ru.ttf', True, False)
    config.font_replacement_map[('Quicksand-Regular.ttf', True, True)] = ('russificator/Quicksand-Regular-ru.ttf', True, True)
    config.font_replacement_map[('SourceHanSansLite.ttf', False, False)] = ('russificator/SourceHanSansLite-ru.ttf', False, False)
    config.font_replacement_map[('SourceHanSansLite.ttf', False, True)] = ('russificator/SourceHanSansLite-ru.ttf', False, True)
    config.font_replacement_map[('SourceHanSansLite.ttf', True, False)] = ('russificator/SourceHanSansLite-ru.ttf', True, False)
    config.font_replacement_map[('SourceHanSansLite.ttf', True, True)] = ('russificator/SourceHanSansLite-ru.ttf', True, True)
    config.font_replacement_map[('fonts/AveriaSerif-Bold.ttf', False, False)] = ('russificator/AveriaSerif-Bold-ru.ttf', False, False)
    config.font_replacement_map[('fonts/AveriaSerif-Bold.ttf', False, True)] = ('russificator/AveriaSerif-Bold-ru.ttf', False, True)
    config.font_replacement_map[('fonts/AveriaSerif-Bold.ttf', True, False)] = ('russificator/AveriaSerif-Bold-ru.ttf', True, False)
    config.font_replacement_map[('fonts/AveriaSerif-Bold.ttf', True, True)] = ('russificator/AveriaSerif-Bold-ru.ttf', True, True)
    config.font_replacement_map[('fonts/AveriaSerif-BoldItalic.ttf', False, False)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', False, False)
    config.font_replacement_map[('fonts/AveriaSerif-BoldItalic.ttf', False, True)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', False, True)
    config.font_replacement_map[('fonts/AveriaSerif-BoldItalic.ttf', True, False)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', True, False)
    config.font_replacement_map[('fonts/AveriaSerif-BoldItalic.ttf', True, True)] = ('russificator/AveriaSerif-BoldItalic-ru.ttf', True, True)
    config.font_replacement_map[('fonts/AveriaSerif-Italic.ttf', False, False)] = ('russificator/AveriaSerif-Italic-ru.ttf', False, False)
    config.font_replacement_map[('fonts/AveriaSerif-Italic.ttf', False, True)] = ('russificator/AveriaSerif-Italic-ru.ttf', False, True)
    config.font_replacement_map[('fonts/AveriaSerif-Italic.ttf', True, False)] = ('russificator/AveriaSerif-Italic-ru.ttf', True, False)
    config.font_replacement_map[('fonts/AveriaSerif-Italic.ttf', True, True)] = ('russificator/AveriaSerif-Italic-ru.ttf', True, True)
    config.font_replacement_map[('fonts/AveriaSerif-Regular.ttf', False, False)] = ('russificator/AveriaSerif-Regular-ru.ttf', False, False)
    config.font_replacement_map[('fonts/AveriaSerif-Regular.ttf', False, True)] = ('russificator/AveriaSerif-Regular-ru.ttf', False, True)
    config.font_replacement_map[('fonts/AveriaSerif-Regular.ttf', True, False)] = ('russificator/AveriaSerif-Regular-ru.ttf', True, False)
    config.font_replacement_map[('fonts/AveriaSerif-Regular.ttf', True, True)] = ('russificator/AveriaSerif-Regular-ru.ttf', True, True)
    config.font_replacement_map[('fonts/Halogen.otf', False, False)] = ('russificator/Halogen-ru.ttf', False, False)
    config.font_replacement_map[('fonts/Halogen.otf', False, True)] = ('russificator/Halogen-ru.ttf', False, True)
    config.font_replacement_map[('fonts/Halogen.otf', True, False)] = ('russificator/Halogen-ru.ttf', True, False)
    config.font_replacement_map[('fonts/Halogen.otf', True, True)] = ('russificator/Halogen-ru.ttf', True, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Bold.otf', False, False)] = ('russificator/OpenDyslexic-Bold-ru.ttf', False, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Bold.otf', False, True)] = ('russificator/OpenDyslexic-Bold-ru.ttf', False, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Bold.otf', True, False)] = ('russificator/OpenDyslexic-Bold-ru.ttf', True, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Bold.otf', True, True)] = ('russificator/OpenDyslexic-Bold-ru.ttf', True, True)
    config.font_replacement_map[('fonts/OpenDyslexic-BoldItalic.otf', False, False)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', False, False)
    config.font_replacement_map[('fonts/OpenDyslexic-BoldItalic.otf', False, True)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', False, True)
    config.font_replacement_map[('fonts/OpenDyslexic-BoldItalic.otf', True, False)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', True, False)
    config.font_replacement_map[('fonts/OpenDyslexic-BoldItalic.otf', True, True)] = ('russificator/OpenDyslexic-BoldItalic-ru.ttf', True, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Italic.otf', False, False)] = ('russificator/OpenDyslexic-Italic-ru.ttf', False, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Italic.otf', False, True)] = ('russificator/OpenDyslexic-Italic-ru.ttf', False, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Italic.otf', True, False)] = ('russificator/OpenDyslexic-Italic-ru.ttf', True, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Italic.otf', True, True)] = ('russificator/OpenDyslexic-Italic-ru.ttf', True, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Regular.otf', False, False)] = ('russificator/OpenDyslexic-Regular-ru.ttf', False, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Regular.otf', False, True)] = ('russificator/OpenDyslexic-Regular-ru.ttf', False, True)
    config.font_replacement_map[('fonts/OpenDyslexic-Regular.otf', True, False)] = ('russificator/OpenDyslexic-Regular-ru.ttf', True, False)
    config.font_replacement_map[('fonts/OpenDyslexic-Regular.otf', True, True)] = ('russificator/OpenDyslexic-Regular-ru.ttf', True, True)
    config.font_replacement_map[('fonts/Quicksand-Bold.ttf', False, False)] = ('russificator/Quicksand-Bold-ru.ttf', False, False)
    config.font_replacement_map[('fonts/Quicksand-Bold.ttf', False, True)] = ('russificator/Quicksand-Bold-ru.ttf', False, True)
    config.font_replacement_map[('fonts/Quicksand-Bold.ttf', True, False)] = ('russificator/Quicksand-Bold-ru.ttf', True, False)
    config.font_replacement_map[('fonts/Quicksand-Bold.ttf', True, True)] = ('russificator/Quicksand-Bold-ru.ttf', True, True)
    config.font_replacement_map[('fonts/Quicksand-Regular.ttf', False, False)] = ('russificator/Quicksand-Regular-ru.ttf', False, False)
    config.font_replacement_map[('fonts/Quicksand-Regular.ttf', False, True)] = ('russificator/Quicksand-Regular-ru.ttf', False, True)
    config.font_replacement_map[('fonts/Quicksand-Regular.ttf', True, False)] = ('russificator/Quicksand-Regular-ru.ttf', True, False)
    config.font_replacement_map[('fonts/Quicksand-Regular.ttf', True, True)] = ('russificator/Quicksand-Regular-ru.ttf', True, True)
    config.font_replacement_map[('fonts/SourceHanSansLite.ttf', False, False)] = ('russificator/SourceHanSansLite-ru.ttf', False, False)
    config.font_replacement_map[('fonts/SourceHanSansLite.ttf', False, True)] = ('russificator/SourceHanSansLite-ru.ttf', False, True)
    config.font_replacement_map[('fonts/SourceHanSansLite.ttf', True, False)] = ('russificator/SourceHanSansLite-ru.ttf', True, False)
    config.font_replacement_map[('fonts/SourceHanSansLite.ttf', True, True)] = ('russificator/SourceHanSansLite-ru.ttf', True, True)
