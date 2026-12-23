"""Creates dev/bench/texts/: made-up support tickets and emails, the same on every run.

Names, companies, numbers and addresses are invented;
domains are reserved for documentation (example.com and friends).
  subject  ticket titles and chat messages, below 120 characters (lingua uses 1- to 5-grams)
  ticket   tickets of a few sentences
  email    emails with greeting, signature, sometimes a log excerpt or a quoted reply
"""
import json, pathlib, random
random.seed(20261223)
SHARE = {"de": 26, "en": 26, "fr": 8, "es": 7, "it": 6, "nl": 5, "pl": 5, "pt": 4, "cs": 4, "hu": 3, "tr": 3, "sv": 3}
L = {
"de": dict(hi=["Hallo,", "Guten Tag,", "Sehr geehrte Damen und Herren,", "Hallo {n},"], bye=["Mit freundlichen Grüßen", "Viele Grüße", "Danke und LG", "Beste Grüße"], wrote="Am {d} schrieb {n}:",
 subj=["Rechnung {o} falsch", "Login geht nicht", "Bestellung {o} noch nicht angekommen", "Passwort zurücksetzen funktioniert nicht", "Bitte um Rückruf", "Dringend: Zahlung doppelt abgebucht", "Frage zur Rücksendung", "App stürzt beim Start ab", "Kündigung meines Abos", "Danke, hat geklappt!", "Wann kommt mein Paket?", "Adresse ändern"],
 s=["ich habe am {d} eine Bestellung mit der Nummer {o} aufgegeben, aber bis heute keine Versandbestätigung erhalten.", "Könnten Sie bitte prüfen, ob die Zahlung bei Ihnen eingegangen ist?", "Seit dem letzten Update stürzt die App jedes Mal ab, wenn ich auf „Einstellungen“ tippe.", "Ich habe schon versucht, den Cache zu leeren und das Gerät neu zu starten, leider ohne Erfolg.", "Auf der Rechnung fehlt unsere UID-Nummer, bitte stellen Sie uns eine korrigierte Version aus.", "Der Betrag von {e} wurde zweimal von meinem Konto abgebucht.", "Im Anhang finden Sie einen Screenshot der Fehlermeldung.", "Das Paket wurde laut Sendungsverfolgung zugestellt, bei uns ist aber nichts angekommen.", "Ich möchte die Ware zurückschicken, weil die Größe nicht passt.", "Können Sie mir sagen, wie lange die Bearbeitung ungefähr dauert?", "Wir benötigen für unser Team fünf weitere Zugänge und hätten gerne ein Angebot.", "Wenn ich mich anmelde, kommt immer die Meldung, dass mein Benutzerkonto gesperrt ist.", "Bitte bestätigen Sie mir die Kündigung schriftlich zum nächstmöglichen Zeitpunkt.", "Falls Sie weitere Informationen brauchen, erreichen Sie mich am besten vormittags per Telefon."]),
"en": dict(hi=["Hi,", "Hello,", "Dear support team,", "Hi {n},"], bye=["Kind regards", "Thanks", "Best regards", "Many thanks"], wrote="On {d}, {n} wrote:",
 subj=["Invoice {o} is wrong", "Can't log in", "Order {o} hasn't arrived", "Password reset email never comes", "Please call me back", "URGENT: charged twice", "Question about a return", "App crashes on startup", "Cancel my subscription", "Works now, thank you!", "Where is my parcel?", "Change delivery address", "Export to CSV broken"],
 s=["I placed order {o} on {d} and still haven't received a shipping confirmation.", "Could you please check whether my payment has gone through?", "Since the last update the app crashes every time I open the settings page.", "I already tried clearing the cache and restarting my phone, but that didn't help.", "Our VAT number is missing from the invoice, so please send us a corrected version.", "The amount of {e} was taken from my account twice.", "I've attached a screenshot of the error message.", "Tracking says the parcel was delivered, but nothing has turned up here.", "I'd like to send the item back because it doesn't fit.", "Can you tell me roughly how long this is going to take?", "We need five more seats for our team and would like to get a quote.", "Whenever I try to sign in it says that my account has been locked.", "Please confirm in writing that my contract has been cancelled.", "If you need anything else, mornings are the best time to reach me by phone."]),
"fr": dict(hi=["Bonjour,", "Madame, Monsieur,", "Bonjour {n},"], bye=["Cordialement", "Bien à vous", "Merci d'avance"], wrote="Le {d}, {n} a écrit :",
 subj=["Facture {o} incorrecte", "Impossible de me connecter", "Commande {o} non reçue", "Mot de passe oublié", "Demande de remboursement", "Où est mon colis ?", "L'application plante au démarrage", "Merci, c'est réglé !"],
 s=["J'ai passé la commande {o} le {d} et je n'ai toujours pas reçu de confirmation d'expédition.", "Pourriez-vous vérifier si mon paiement a bien été enregistré ?", "Depuis la dernière mise à jour, l'application se ferme dès que j'ouvre les paramètres.", "J'ai déjà vidé le cache et redémarré mon téléphone, sans succès.", "Notre numéro de TVA n'apparaît pas sur la facture, merci de nous envoyer une version corrigée.", "Le montant de {e} a été débité deux fois de mon compte.", "Vous trouverez ci-joint une capture d'écran du message d'erreur.", "Je souhaite renvoyer l'article car la taille ne convient pas.", "Pouvez-vous me dire combien de temps cela va prendre ?", "Si vous avez besoin d'autres informations, je suis joignable le matin par téléphone."]),
"es": dict(hi=["Hola,", "Buenos días,", "Estimados señores:"], bye=["Un saludo", "Saludos cordiales", "Muchas gracias"], wrote="El {d}, {n} escribió:",
 subj=["Factura {o} incorrecta", "No puedo iniciar sesión", "El pedido {o} no ha llegado", "Olvidé mi contraseña", "Solicitud de reembolso", "¿Dónde está mi paquete?", "La aplicación se cierra sola", "Ya funciona, gracias"],
 s=["Hice el pedido {o} el {d} y todavía no he recibido la confirmación de envío.", "¿Podrían comprobar si el pago se ha realizado correctamente?", "Desde la última actualización la aplicación se cierra cada vez que abro los ajustes.", "Ya he borrado la caché y reiniciado el teléfono, pero no ha servido de nada.", "En la factura falta nuestro número de identificación fiscal, por favor envíen una versión corregida.", "Me han cobrado dos veces el importe de {e}.", "Adjunto una captura de pantalla del mensaje de error.", "Quisiera devolver el artículo porque la talla no es la correcta.", "¿Me pueden decir cuánto tiempo tardará aproximadamente?", "Si necesitan más información, pueden llamarme por la mañana."]),
"it": dict(hi=["Buongiorno,", "Salve,", "Gentile assistenza,"], bye=["Cordiali saluti", "Grazie mille", "Distinti saluti"], wrote="Il {d} {n} ha scritto:",
 subj=["Fattura {o} errata", "Non riesco ad accedere", "Ordine {o} non arrivato", "Password dimenticata", "Richiesta di rimborso", "Dov'è il mio pacco?", "L'app si blocca all'avvio"],
 s=["Ho effettuato l'ordine {o} il {d} e non ho ancora ricevuto la conferma di spedizione.", "Potreste verificare se il pagamento è andato a buon fine?", "Dopo l'ultimo aggiornamento l'app si chiude ogni volta che apro le impostazioni.", "Ho già svuotato la cache e riavviato il telefono, ma senza risultato.", "Sulla fattura manca la nostra partita IVA, vi prego di inviarci una versione corretta.", "L'importo di {e} mi è stato addebitato due volte.", "In allegato trovate uno screenshot del messaggio di errore.", "Vorrei restituire l'articolo perché la taglia non va bene.", "Se vi servono altre informazioni potete chiamarmi la mattina."]),
"nl": dict(hi=["Hallo,", "Beste,", "Geachte heer/mevrouw,"], bye=["Met vriendelijke groet", "Alvast bedankt", "Groeten"], wrote="Op {d} schreef {n}:",
 subj=["Factuur {o} klopt niet", "Ik kan niet inloggen", "Bestelling {o} niet ontvangen", "Wachtwoord vergeten", "Waar blijft mijn pakket?", "App loopt vast bij het opstarten"],
 s=["Ik heb op {d} bestelling {o} geplaatst, maar nog steeds geen verzendbevestiging ontvangen.", "Kunt u nakijken of mijn betaling goed is binnengekomen?", "Sinds de laatste update sluit de app af zodra ik de instellingen open.", "Ik heb de cache al geleegd en mijn telefoon opnieuw opgestart, maar dat hielp niet.", "Ons btw-nummer ontbreekt op de factuur, graag ontvangen wij een gecorrigeerde versie.", "Het bedrag van {e} is twee keer van mijn rekening afgeschreven.", "In de bijlage vindt u een schermafbeelding van de foutmelding.", "Ik wil het artikel graag terugsturen omdat de maat niet past."]),
"pl": dict(hi=["Dzień dobry,", "Witam,", "Szanowni Państwo,"], bye=["Pozdrawiam", "Z poważaniem", "Dziękuję"], wrote="Dnia {d} {n} napisał(a):",
 subj=["Błędna faktura {o}", "Nie mogę się zalogować", "Zamówienie {o} nie dotarło", "Nie pamiętam hasła", "Gdzie jest moja paczka?", "Aplikacja się zawiesza"],
 s=["Dnia {d} złożyłem zamówienie {o} i do tej pory nie otrzymałem potwierdzenia wysyłki.", "Czy mogą Państwo sprawdzić, czy płatność została zaksięgowana?", "Od ostatniej aktualizacji aplikacja zamyka się za każdym razem, gdy otwieram ustawienia.", "Wyczyściłem już pamięć podręczną i uruchomiłem telefon ponownie, ale to nie pomogło.", "Na fakturze brakuje naszego numeru NIP, proszę o przesłanie poprawionej wersji.", "Kwota {e} została pobrana z mojego konta dwa razy.", "W załączniku przesyłam zrzut ekranu z komunikatem o błędzie.", "Chciałbym zwrócić towar, ponieważ rozmiar jest nieodpowiedni."]),
"pt": dict(hi=["Olá,", "Bom dia,", "Prezados,"], bye=["Atenciosamente", "Obrigado", "Cumprimentos"], wrote="Em {d}, {n} escreveu:",
 subj=["Fatura {o} errada", "Não consigo entrar na conta", "Pedido {o} não chegou", "Esqueci minha senha", "Onde está a minha encomenda?"],
 s=["Fiz o pedido {o} no dia {d} e ainda não recebi a confirmação de envio.", "Vocês podem verificar se o pagamento foi processado?", "Desde a última atualização o aplicativo fecha sempre que abro as configurações.", "Já limpei o cache e reiniciei o telefone, mas não adiantou.", "O valor de {e} foi cobrado duas vezes na minha conta.", "Segue em anexo uma captura de tela da mensagem de erro.", "Gostaria de devolver o produto porque o tamanho não serve."]),
"cs": dict(hi=["Dobrý den,", "Ahoj,"], bye=["S pozdravem", "Děkuji", "Hezký den"], wrote="Dne {d} {n} napsal(a):",
 subj=["Chybná faktura {o}", "Nemohu se přihlásit", "Objednávka {o} nedorazila", "Zapomenuté heslo", "Kde je můj balík?"],
 s=["Dne {d} jsem vytvořil objednávku {o} a dosud jsem nedostal potvrzení o odeslání.", "Můžete prosím ověřit, zda platba proběhla v pořádku?", "Od poslední aktualizace se aplikace ukončí pokaždé, když otevřu nastavení.", "Mezipaměť jsem už vymazal a telefon restartoval, ale nepomohlo to.", "Částka {e} mi byla z účtu stržena dvakrát.", "V příloze posílám snímek obrazovky s chybovou zprávou.", "Rád bych zboží vrátil, protože velikost nesedí."]),
"hu": dict(hi=["Jó napot kívánok!", "Üdvözlöm!", "Tisztelt Ügyfélszolgálat!"], bye=["Üdvözlettel", "Köszönettel"], wrote="{n} ezt írta ({d}):",
 subj=["Hibás számla: {o}", "Nem tudok bejelentkezni", "Nem érkezett meg a rendelésem", "Elfelejtett jelszó", "Hol van a csomagom?"],
 s=["{d} napon leadtam a(z) {o} számú rendelést, de még nem kaptam visszaigazolást a szállításról.", "Meg tudnák nézni, hogy beérkezett-e a befizetésem?", "A legutóbbi frissítés óta az alkalmazás mindig bezárul, amikor megnyitom a beállításokat.", "Már töröltem a gyorsítótárat és újraindítottam a telefont, de nem segített.", "A(z) {e} összeget kétszer vonták le a számlámról.", "Mellékelten küldöm a hibaüzenet képernyőképét."]),
"tr": dict(hi=["Merhaba,", "İyi günler,", "Sayın yetkili,"], bye=["Saygılarımla", "Teşekkürler", "İyi çalışmalar"], wrote="{n}, {d} tarihinde şunu yazdı:",
 subj=["{o} numaralı fatura yanlış", "Giriş yapamıyorum", "Siparişim hâlâ gelmedi", "Şifremi unuttum", "Kargom nerede?"],
 s=["{d} tarihinde {o} numaralı siparişi verdim ama hâlâ kargo onayı almadım.", "Ödememin size ulaşıp ulaşmadığını kontrol edebilir misiniz?", "Son güncellemeden beri ayarları her açtığımda uygulama kapanıyor.", "Önbelleği temizledim ve telefonu yeniden başlattım, fakat işe yaramadı.", "Hesabımdan {e} iki kez çekildi.", "Hata mesajının ekran görüntüsünü ekte gönderiyorum."]),
"sv": dict(hi=["Hej,", "God dag,", "Hej {n},"], bye=["Med vänliga hälsningar", "Tack på förhand", "Hälsningar"], wrote="Den {d} skrev {n}:",
 subj=["Faktura {o} är fel", "Kan inte logga in", "Beställning {o} har inte kommit", "Glömt lösenord", "Var är mitt paket?"],
 s=["Jag gjorde beställning {o} den {d} men har fortfarande inte fått någon leveransbekräftelse.", "Kan ni kontrollera om min betalning har kommit fram?", "Sedan den senaste uppdateringen kraschar appen varje gång jag öppnar inställningarna.", "Jag har redan rensat cacheminnet och startat om telefonen, men det hjälpte inte.", "Beloppet {e} har dragits två gånger från mitt konto.", "Jag bifogar en skärmbild av felmeddelandet."]),
}
NAMES = ["Alex Muster", "Kim Beispiel", "Robin Exempel", "Sascha Probe", "Dominique Specimen", "Noa Testova", "Jo Sample", "Luca Esempio"]
FIRMS = ["Beispiel GmbH", "Example Ltd", "Muster & Partner", "Sample Logistics", "Acme Handels KG"]
LOG = ["Error: ECONNRESET at TLSSocket.onStreamRead (node:internal/stream_base_commons:216:20)", "HTTP 502 Bad Gateway https://shop.example.com/api/v2/orders/{o}", "[{d} 08:14:52] WARN sync failed (code=E4012, retry=3)", "com.example.app.SettingsActivity: java.lang.NullPointerException"]
r = random
def fill(t):
    return (t.replace("{o}", r.choice(["#", "", "A-"]) + str(r.randint(10000, 999999))).replace("{d}", f"{r.randint(1,28):02}.{r.randint(1,12):02}.{r.choice([2025,2026])}")
             .replace("{e}", f"{r.randint(5,900)},{r.randint(0,99):02} €").replace("{n}", r.choice(NAMES)))
def body(l, k):
    s = r.sample(l["s"], min(k, len(l["s"])))
    out = ""
    for i, x in enumerate(s): out += ("" if i == 0 else r.choice([" ", " ", " ", "\n", "\n\n"])) + fill(x)
    return out
def signature():
    n = r.choice(NAMES)
    return f"{n}\n{r.choice(FIRMS)}\nTel. +00 {r.randint(100,999)} {r.randint(100000,999999)}\n{n.split()[0].lower()}@example.{r.choice(['com','org','net'])}"
def make(lang, kind):
    l = L[lang]
    if kind == "subject":
        t = fill(r.choice(l["subj"])) if r.random() < .7 else fill(r.choice(l["s"]))
        t = r.choice(["", "", "", "Re: ", "Fwd: ", "AW: "]) + t
        t = r.choice([t, t, t, t.lower(), t + "!!"])
        return t if len(t) < 120 else fill(r.choice(l["subj"]))
    if kind == "ticket": return (fill(r.choice(l["hi"])) + "\n" if r.random() < .5 else "") + body(l, r.randint(2, 5))
    t = fill(r.choice(l["hi"])) + "\n\n" + body(l, r.randint(4, 8))
    if r.random() < .35: t += "\n\n" + "\n".join(fill(x) for x in r.sample(LOG, r.randint(1, 3)))
    t += "\n\n" + r.choice(l["bye"]) + "\n" + signature()
    if r.random() < .5: t += "\n\n" + fill(l["wrote"]) + "\n" + "\n".join("> " + x for x in (fill(r.choice(l["hi"])) + "\n" + body(l, r.randint(3, 6))).split("\n"))
    return t
langs = [k for k, n in SHARE.items() for _ in range(n)]
rows = [dict(lang=lang, kind=kind, text=make(lang, kind)) for kind, n in [("subject", 2), ("ticket", 2), ("email", 2)] for lang in langs for _ in range(n)]
r.shuffle(rows)
for name in ["subject", "ticket", "email", "all"]:
    t = [x["text"] for x in rows if name in (x["kind"], "all")]
    (pathlib.Path(__file__).parent / f"texts/{name}.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf8")
    n = sorted(map(len, t)); print(f"{name:8} {len(t)} texts, characters: min {n[0]}, median {n[len(n)//2]}, max {n[-1]}, mean {sum(n)/len(n):.0f}; distinct {len(set(t))}")
