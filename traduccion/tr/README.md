# Türkçe çeviri / Turkish translation

Yardımın için teşekkürler! Hiçbir şey kurman gerekmiyor: çeviri GitHub sayfasında yapılabilir. İstersen kendi bilgisayarında da çalışabilir ve sonucu oyunun içinde duyabilirsin.

Thank you for helping! You don't need to install anything: you can translate on the GitHub website. If you prefer, you can also work on your own computer and hear the result in the game.

---

## Türkçe

### Bu klasörde neler var

- `lote_001.txt`: ilk bölüm, 220 metin. Önce bunu çevir.
- `GLOSARIO.md`: oyunda sık geçen kelimelerin listesi. Son sütun boş; kullanmak istediğin Türkçe kelimeyi oraya yazabilirsin.

### Metinler nasıl çevrilir

`lote_001.txt` dosyasında her metnin bir numarası ve üç satırı var:

```
14
EN: Options
ES: Opciones
TR: 
```

`EN` İngilizcesi, `ES` oyunun asıl dili olan İspanyolcasıdır. Sen yalnızca `TR:` satırını doldurursun:

```
TR: Seçenekler
```

Kurallar:

1. `EN` ve `ES` satırlarını ve numaraları değiştirme.
2. Süslü parantez içindekileri olduğu gibi bırak: `{nombre}`, `{n}`, `{d}`. Oyun oraya bir isim ya da sayı koyar. Cümle içindeki yerini değiştirebilirsin, ama içindeki kelimeyi çevirme.
3. Türkçede isimlere ek gelir (`Ankara'ya`, `Ayşe'nin`). Oyun eki kendisi ekleyemez, bu yüzden ek gerektirmeyen bir cümle kur. Örneğin "{nombre}'ye gidiyorsun" yerine "Hedef: {nombre}".
4. `\n` yazıyorsa onu da bırak: yeni satır demektir.
5. `[o|a]` gibi işaretler İspanyolcada erkek ve kadın içindir. Türkçede gerekmez, yazma.
6. Kısa ve doğal yaz: her şeyi ekran okuyucu okuyor. Kişi, sokak ve çete adları İspanyolca kalır.
7. Bilmediğin bir metni boş bırak ve devam et. Hepsini bir günde bitirmen gerekmiyor.

Yapay zekâ kullanabilirsin, ama her cümleyi kendin oku ve düzelt.

### A yolu: GitHub sayfasında, hiçbir şey kurmadan

1. GitHub hesabınla giriş yap ve `lote_001.txt` dosyasını aç.
2. "Edit this file" düğmesine bas. GitHub senin için bir kopya (fork) oluşturmayı önerirse "Fork this repository" düğmesine bas.
3. `TR:` satırlarını doldur. Daha rahat olacaksa metnin tamamını kopyala, Not Defteri'nde çevir ve geri yapıştır.
4. "Commit changes" düğmesine, sonra "Propose changes" düğmesine bas.
5. Açılan sayfada "Create pull request" düğmesine bas, açılan formda aynı düğmeye bir kez daha bas. Hepsi bu!

Bu sana zor gelirse dosyayı Not Defteri'nde doldur ve 331 numaralı konuya yorum olarak yapıştır ya da ekle. Gerisini biz yaparız.

### B yolu: kendi bilgisayarında, sonucu duyarak

1. [Python 3.15](https://www.python.org/downloads/) ve [Git](https://git-scm.com/downloads) programlarını kur. Python kurulurken "Add python.exe to PATH" kutusunu işaretle.
2. GitHub'da projenin sayfasında "Fork" düğmesine bas. Sonra bir komut penceresi aç ve kendi kullanıcı adınla şunu yaz:
   `git clone https://github.com/KULLANICI_ADIN/PuertoBravo.git`
3. `PuertoBravo` klasöründe `entorno.bat` dosyasını çalıştır. Gereken her şeyi kendisi kurar; bu yalnızca bir kez yapılır.
4. `traduccion\tr\lote_001.txt` dosyasını Not Defteri'nde çevir ve UTF-8 olarak kaydet.
5. Aynı klasörde bir komut penceresi aç ve şu iki satırı sırayla çalıştır:
   `.venv\Scripts\python.exe herramientas\i18n\lote_texto.py juntar tr`
   `.venv\Scripts\python.exe herramientas\i18n\fusionar.py --idioma tr --instalar`
   Birincisi çevirini denetler ve hatalı metinlerin numarasını söyler.
6. `jugar.bat` ile oyunu aç ve Seçenekler'de (Options) dili Türkçe yap. Henüz çevrilmemiş metinler başka bir dilde okunur.
7. Değişiklikleri gönder:
   `git add traduccion/tr`
   `git commit -m "Turkish translation: first batch"`
   `git push`
   Sonra GitHub'da "Compare & pull request" düğmesine bas.

Yeni bir bölüm istediğinde konuya yaz, sana `lote_002.txt` dosyasını hazırlarız.

---

## English

### What is in this folder

- `lote_001.txt`: the first part, 220 texts. Translate this one first.
- `GLOSARIO.md`: the words that come up all the time. The last column is empty: write there the Turkish word you want to use.

### How to translate

In `lote_001.txt` every text has a number and three lines: `EN`, the English; `ES`, the Spanish original; and `TR:`, the only one you fill in.

1. Don't change the numbers or the `EN` and `ES` lines.
2. Keep what is inside braces exactly as it is: `{nombre}`, `{n}`. The game puts a name or a number there. You can move it, but don't translate the word inside.
3. Turkish adds endings to names, and the game cannot add them by itself. Use a sentence that doesn't need one: "Hedef: {nombre}" instead of "{nombre}'ye gidiyorsun".
4. Keep `\n`: it means a new line.
5. Marks such as `[o|a]` are for man and woman in Spanish. Turkish doesn't need them: leave them out.
6. Write short, natural sentences: a screen reader says everything. Names of people, streets and gangs stay in Spanish.
7. If you don't know how to translate one, leave it empty and go on. There is no hurry.

You can use artificial intelligence, but read and correct every sentence yourself.

### Way A: on the GitHub website, installing nothing

1. Sign in to GitHub and open `lote_001.txt`.
2. Press "Edit this file". If GitHub offers to make a copy for you, press "Fork this repository".
3. Fill in the `TR:` lines. If it is easier, copy the whole text, translate it in Notepad and paste it back.
4. Press "Commit changes" and then "Propose changes".
5. On the next page press "Create pull request", and once more in the form that opens. That's all!

If this is difficult, fill in the file in Notepad and paste or attach it in issue 331. We will do the rest.

### Way B: on your computer, hearing the result

1. Install [Python 3.15](https://www.python.org/downloads/), ticking "Add python.exe to PATH", and [Git](https://git-scm.com/downloads).
2. Press "Fork" on the project page, and then run, with your user name: `git clone https://github.com/YOUR_NAME/PuertoBravo.git`
3. In the `PuertoBravo` folder run `entorno.bat`. It installs everything needed, only once.
4. Translate `traduccion\tr\lote_001.txt` in Notepad and save it as UTF-8.
5. Open a command window in that folder and run these two lines, one after the other:
   `.venv\Scripts\python.exe herramientas\i18n\lote_texto.py juntar tr`
   `.venv\Scripts\python.exe herramientas\i18n\fusionar.py --idioma tr --instalar`
   The first one checks your work and tells you the number of any text with a mistake.
6. Start the game with `jugar.bat` and choose Turkish in Options. What is not translated yet is read in another language.
7. Send your changes: `git add traduccion/tr`, `git commit -m "Turkish translation: first batch"`, `git push`, and press "Compare & pull request" on GitHub.

When you want another part, write in the issue and we will prepare `lote_002.txt`.
