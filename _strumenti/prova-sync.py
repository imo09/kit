"""Prova della sincronizzazione di scorta con un Dropbox finto e più dispositivi. Uso: python3 _strumenti/prova-sync.py [cartella immagini]"""
import functools, http.server, json, os, sys, threading
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IMG = sys.argv[1] if len(sys.argv) > 1 else None
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "Dropbox-API-Result"}
PW = "password di prova"

class Quieto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Dropbox:
    def __init__(self): self.file, self.rev, self.n, self.guasto, self.revocato, self.durante = {}, 0, [], None, False, None
    def __call__(self, route):
        rq = route.request; u = urlparse(rq.url)
        if u.hostname == "www.dropbox.com":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            assert q["client_id"] == "34ucl1iss8pq3l6" and q["code_challenge_method"] == "S256" and q["token_access_type"] == "offline", q
            return route.fulfill(status=302, headers={"Location": q["redirect_uri"] + "?code=C&state=" + q["state"]})
        if rq.method == "OPTIONS": return route.fulfill(status=200, headers=CORS)
        out = lambda s, o, h={}: route.fulfill(status=s, headers={**CORS, **h}, content_type="application/json", body=o if isinstance(o, (str, bytes)) else json.dumps(o))
        k = u.path.split("/")[-1]; self.n.append(k)
        if k == "token": return out(400, {"error": "invalid_grant"}) if self.revocato else out(200, {"access_token": "A", "refresh_token": "R", "expires_in": 14400})
        if k == "revoke": return out(200, "null")
        if self.revocato: return out(401, {"error_summary": "expired_access_token/"})
        if self.guasto: return out(self.guasto, {"error_summary": "guasto"})
        arg = json.loads(rq.headers["dropbox-api-arg"]); p = arg["path"]
        if k == "download":
            if p not in self.file: return out(409, {"error_summary": "path/not_found/"})
            rev, corpo = self.file[p]
            if self.durante: self.durante(); self.durante = None
            return out(200, corpo, {"Dropbox-API-Result": json.dumps({"rev": rev})})
        m = arg["mode"]; t = m[".tag"]
        if not (t == "overwrite" or t == "add" and p not in self.file or t == "update" and p in self.file and m["update"] == self.file[p][0]): return out(409, {"error_summary": "path/conflict/file/"})
        self.rev += 1; self.file[p] = ("r%d" % self.rev, rq.post_data_buffer); return out(200, {"rev": "r%d" % self.rev})

def aspetta(p, js, arg=None, timeout=25000):   # la regola di sicurezza della pagina vieta wait_for_function
    for _ in range(timeout // 100):
        try:
            if p.evaluate(js, arg): return
        except Exception as e:
            if "Execution context" not in str(e) and "null" not in str(e): raise
        p.wait_for_timeout(100)
    raise AssertionError("mai vero: " + js + " " + str(arg) + " - avviso: " + p.evaluate("document.querySelector('#avviso').textContent") + " - icona: " + p.evaluate("document.querySelector('.sincro')?.title"))

def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quieto, directory=QUI)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://localhost:%d/" % srv.server_address[1]
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
        db = Dropbox(); logs = []
        def dispositivo(w=390, h=844, tema="light"):
            c = b.new_context(viewport={"width": w, "height": h}, service_workers="block", accept_downloads=True, locale="it-IT", color_scheme=tema)
            c.route(lambda u: "dropbox" in (urlparse(u).hostname or ""), db)
            p = c.new_page(); p.on("pageerror", lambda e: logs.append(str(e)))
            p.on("console", lambda m: logs.append(m.text) if "Security Policy" in m.text else None)
            p.goto(base); pronto(p); return p
        def pronto(p): aspetta(p, "document.querySelector('#testa .sincro') && !document.querySelector('#splash')")
        detto = lambda p, t: aspetta(p, "t => document.querySelector('#avviso').textContent.includes(t)", t)
        icona = lambda p, s: aspetta(p, "s => document.querySelector('.sincro .ciclo.c-' + s)", s)
        nomi = lambda p, k="contatti": sorted(p.evaluate("k => vivi(k).map(x => x.nome || x.titolo)", k))
        nuovo = lambda p, n: p.evaluate("n => { registra('contatti', { nome: n }); }", n)
        foto = lambda p, n: IMG and p.screenshot(path=os.path.join(IMG, "sco-" + n + ".png"))
        def collega(p):
            p.click(".sincro"); detto(p, "collegalo da qui"); p.wait_for_timeout(300); foto(p, "impostazioni")
            p.click("[data-a=sync-collega]"); p.wait_for_selector("#f-s-pw", timeout=20000)
        def password(p, x=PW):
            p.fill("#f-s-pw", x)
            if p.locator("#f-s-pw2").count(): p.fill("#f-s-pw2", x)
            p.click(".foglio .btn.primario")
        def allinea(p): p.evaluate("document.querySelector('#avviso').textContent = ''"); p.click(".sincro"); detto(p, "Allineato")
        ok = lambda n: print("ok  ", n)

        A = dispositivo(); icona(A, "spenta"); foto(A, "spenta"); nuovo(A, "Anna")
        A.evaluate("""async () => { const f = new File([new Uint8Array([1,2,3,250])], 'carta.pdf', { type: 'application/pdf' }); const a = await salvaAllegato(f); registra('documenti', { titolo: 'Carta', allegati: [a] }); }""")
        collega(A); A.wait_for_timeout(1500); foto(A, "password"); A.fill("#f-s-pw", "corta"); A.click(".foglio .btn.primario"); detto(A, "almeno 8"); password(A); detto(A, "Allineato con Dropbox"); icona(A, "ok"); foto(A, "ok")
        tutto = b"".join(c for _, c in db.file.values()); assert b"Anna" not in tutto and b"carta" not in tutto and len(db.file) == 2, db.file.keys(); ok("A collega: password scelta, dati e allegato cifrati su Dropbox")

        B = dispositivo(320, 640, "dark"); nuovo(B, "Bruno"); collega(B); password(B, "sbagliata!"); detto(B, "Password sbagliata"); password(B); detto(B, "arrivate novità"); icona(B, "ok"); foto(B, "scuro-320")
        assert nomi(B) == ["Anna", "Bruno"]; r = B.evaluate("async () => { const a = vivi('documenti')[0].allegati[0], x = await leggiAllegato(a.id); return [x.nome, [...new Uint8Array(await x.blob.arrayBuffer())]]; }"); assert r == ["carta.pdf", [1, 2, 3, 250]], r; ok("B: password sbagliata respinta, poi unione e allegato arrivato intero")
        larga = B.evaluate("[document.documentElement.scrollWidth <= innerWidth, Math.min(...[...document.querySelectorAll('#testa .tasto-ic')].map(x => x.getBoundingClientRect().left)) >= 0, Math.max(...[...document.querySelectorAll('#testa .tasto-ic')].map(x => x.getBoundingClientRect().right)) <= innerWidth]"); assert larga == [True] * 3, larga

        n = len(db.n); B.wait_for_timeout(7500); assert db.n[n:].count("upload") == 0; ok("nessun giro a vuoto")
        allinea(A); assert nomi(A) == ["Anna", "Bruno"]; ok("tocco sull'icona di A: arrivano le novità")
        nuovo(A, "Carla"); icona(A, "attesa"); icona(A, "ok"); allinea(B); assert "Carla" in nomi(B); ok("modifica: anello, poi invio da solo")
        B.evaluate("elimina('contatti', vivi('contatti').find(x => x.nome === 'Anna').id)"); allinea(B); allinea(A); assert "Anna" not in nomi(A); ok("eliminazione: arriva e non torna")

        # modifica di B mentre A sta scaricando: il primo invio va in conflitto, si rifà
        nuovo(A, "Dino"); nuovo(B, "Elio"); vecchio = dict(db.file); allinea(B); nuovoF = dict(db.file); db.file = vecchio
        db.durante = lambda: db.file.update(nuovoF); allinea(A); allinea(B); assert nomi(A) == nomi(B) == ["Bruno", "Carla", "Dino", "Elio"], (nomi(A), nomi(B)); ok("due dispositivi insieme: nessuna modifica persa")

        A.reload(); pronto(A); detto(A, "Allineato con Dropbox"); assert A.locator("#f-s-pw").count() == 0; ok("riapertura: esito detto, password non richiesta")
        assert A.evaluate("async () => { const c = await idb('kv','readonly',s=>s.get('sync')); try { await crypto.subtle.exportKey('raw', c.k); return false; } catch (e) { return !JSON.stringify(c).includes('password di prova'); } }"); ok("password non conservata, chiave non leggibile")

        A.context.set_offline(True); A.wait_for_timeout(200); icona(A, "rete"); A.click(".sincro"); detto(A, "Senza rete"); nuovo(A, "Fabio"); A.wait_for_timeout(300); foto(A, "rete"); A.context.set_offline(False); icona(A, "ok"); allinea(B); assert "Fabio" in nomi(B); ok("senza rete: trattino, poi riparte da solo")
        db.guasto = 500; A.click(".sincro"); detto(A, "Non allineato"); icona(A, "errore"); foto(A, "errore"); db.guasto = None; allinea(A); icona(A, "ok"); ok("errore: detto e segnato, poi si riprende")
        # il file altrui non si tocca
        salvo = db.file["/dati.scorta"]; db.file["/dati.scorta"] = ("rX", b"{\"altro\":1}"); A.click(".sincro"); detto(A, "non si legge"); assert db.file["/dati.scorta"][1] == b"{\"altro\":1}"; db.file["/dati.scorta"] = salvo; allinea(A); ok("file illeggibile su Dropbox: non sovrascritto")

        # si scrive in un modulo mentre arrivano novità: il modulo resta
        B.evaluate("vai('editor', { k: 'contatti' })"); B.wait_for_timeout(300); campo = B.locator("#vista input[type=text]").first; campo.fill("in scrittura"); nuovo(A, "Gina"); allinea(A); B.evaluate("giraDbx()"); aspetta(B, "vivi('contatti').some(x => x.nome === 'Gina')"); assert campo.input_value() == "in scrittura"; B.evaluate("indietro()"); ok("modulo aperto: non si perde quello che si scrive")
        for v in [("editor", {"k": "contatti"}), ("coperture", {}), ("sanitaria", {}), ("adesso", {})]:
            if B.evaluate("v => !!VISTE[v]", v[0]): B.evaluate("([v, p]) => { S.pila = [{ v, p }, { v, p }]; disegna(); }", list(v)); assert B.locator("#testa .sincro").count() == 1 and B.evaluate("document.documentElement.scrollWidth <= innerWidth"); foto(B, "testa-" + v[0])
        B.reload(); pronto(B)

        # password persa: si ricomincia da C, gli altri devono riscriverla e non perdono nulla
        C = dispositivo(); nuovo(C, "Zeno"); collega(C); C.click("[data-a=sync-nuova]"); password(C, "nuova password"); detto(C, "Allineato con Dropbox"); assert nomi(C) == ["Zeno"]
        A.click(".sincro"); A.wait_for_selector("#f-s-pw"); password(A, "nuova password"); detto(A, "Allineato"); allinea(C); assert set(nomi(C)) >= {"Zeno", "Gina", "Bruno"} and nomi(A) == nomi(C), (nomi(A), nomi(C))
        assert sum(1 for x in db.file if x.startswith("/allegati/")) == 1; assert C.evaluate("async () => !!(await leggiAllegato(vivi('documenti')[0].allegati[0].id))"); ok("password persa: si ricomincia, gli altri riuniscono i dati e gli allegati")

        # cancella tutto su C: scollega, A non perde nulla
        C.evaluate("vai('impostazioni')"); C.click("[data-a=cancella-tutto]"); C.click("[data-a=cancella-tutto]"); icona(C, "spenta"); assert nomi(C) == []; allinea(A); assert "Zeno" in nomi(A); ok("Cancella tutti i dati: scollega, gli altri dispositivi restano pieni")
        C.click("[data-a=esempio]"); C.wait_for_timeout(300); C.click("[data-a=sync-collega]"); detto(C, "Dati di esempio"); ok("dati di esempio: mai su Dropbox")

        # importa backup, sostituisci: vale ovunque
        A.evaluate("""async () => { const f = await cifra({ D: Object.assign(vuoto(), { contatti: [{ id: 'bk', nome: 'Dal backup', mod: 1 }] }), allegati: [], creato: new Date().toISOString() }, 'x'.repeat(8)); window.__f = JSON.stringify(f); AZ.ripristino(); }""")
        A.set_input_files("#r-file", {"name": "b.scorta", "mimeType": "application/json", "buffer": A.evaluate("__f").encode()}); A.fill("#f-r-pw", "x" * 8); A.click("[data-m=sostituisci]"); A.click("[data-a=ripristino-ok]"); detto(A, "Backup importato"); allinea(A); assert nomi(A) == ["Dal backup"], nomi(A)
        B.click(".sincro"); B.wait_for_selector("#f-s-pw"); password(B, "nuova password"); detto(B, "Allineato"); print("     B dopo la sostituzione:", nomi(B)); assert "Dal backup" in nomi(B) and "Bruno" not in nomi(B); ok("backup sostituito: vale per tutti")

        db.revocato = True; A.evaluate("DBX.conf.scade = 0"); A.click(".sincro"); detto(A, "ricollega Dropbox"); icona(A, "errore"); db.revocato = False; A.click(".sincro"); detto(A, "non è collegato"); ok("collegamento scaduto: detto, si ricollega da Impostazioni")
        B.evaluate("vai('impostazioni')"); B.click("[data-a=sync-scollega]"); detto(B, "scollegato"); icona(B, "spenta"); assert db.n[-1] == "revoke"; ok("scollega")
        assert not logs, logs
        b.close()
    print("Tutte le prove passano")
main()
