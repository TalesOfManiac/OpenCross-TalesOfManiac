# OpenCross – TalesOfManiac R2

Stan: 1 grudnia 2026. **Kandydat do testów, nie gotowe wydanie gry ani instalatora.**

## Jednorazowe uruchomienie na GitHubie

1. Zaloguj się jako `TalesOfManiac` i otwórz https://github.com/sp-hy/OpenCross/fork . Utwórz publiczny fork o dokładnej nazwie `OpenCross-TalesOfManiac` (gałąź `main`). Nie twórz drugiego forka, jeśli już istnieje.
2. Do forka dodaj `maintenance/prepare.py`, `maintenance/release.json`, `maintenance/talesofmaniac.patch`. **Zastąp** istniejący `.github/workflows/release.yml` plikiem z tego pakietu; nie uruchamiaj oryginalnego workflow wydawniczego.
3. W zakładce Actions włącz workflow forka, jeśli GitHub o to poprosi. Uruchom `TalesOfManiac - upstream sync and validation` przez Run workflow. Możesz dać ChatGPT dostęp do nowego repozytorium i poprosić o dodanie plików zamiast ręcznie przesyłać każdy z nich.
4. Zostaw `publish_enabled: false` do zakończenia implementacji autowalki i instalatora oraz testów w grze. Pliki z kompilacji będą dostępne jako artefakty w Actions; na tym etapie nic nie zostanie udostępnione graczom automatycznie.

## Działanie

- Raz dziennie GitHub sprawdza najnowsze stabilne wydanie `sp-hy/OpenCross`.
- Pobiera kod dokładnego oficjalnego tagu. Nakłada wszystkie nasze poprawki; konflikt przerywa proces.
- Nadaje wersję czteroczłonową, np. `0.8.3.2`. Weryfikuje wersję EXE, kompiluje silnik oraz proxy na standardowym runnerze Windows, wykonuje wszystkie zarejestrowane testy CTest.
- Przechowuje EXE, DLL, sumy SHA-256, metadane pochodzenia i komplet odpowiadających źródeł GPL. Jeżeli publikacja zostanie kiedyś włączona i wszystkie testy przejdą, publikuje je w naszym repozytorium.
- Zmodyfikowany aktualizator sprawdza tylko `TalesOfManiac/OpenCross-TalesOfManiac`. Odrzuca nieprawidłową wersję, pliki z innego źródła i brak SHA-256. Korzysta z oryginalnego mechanizmu podmiany EXE i DLL; automatycznie sprawdza aktualizacje przy starcie zgodnie z zachowaniem upstream, użytkownik wybiera pobranie. Nie zastępuje zasobów tłumaczenia, konfiguracji ani zapisów.
- Nie dołączamy do publicznego repozytorium zasobów gry, instalatora 1.4 ani odzyskanych grafik. Na razie CTest nie zastępuje testów na zainstalowanej grze.
- Zachowujemy GPL-3.0-or-later, LICENSE, CREDITS i modyfikowane źródła. Archiwum źródeł z kompilacji, a nie automatyczny ZIP GitHuba z repozytorium sterującym, jest właściwym kodem odpowiadającym binariom.

## Zakres checkpointu

R1: poprawka nakładania menu (dwa atlasy RDE), opcjonalne automatyczne zatwierdzanie wyników, polskie etykiety menu w angielskim slocie RDE.
R2: izolacja kanału aktualizacji, wymagana suma SHA-256, czteroczłonowa wersja, testy regresji, automatyczny proces kompilacji i bramka publikacji. Prawdziwe atlasy przetestowano lokalnie; nie zostały umieszczone w patchu.

Do ukończenia: zaawansowana autowalka (czary, leczenie, wskrzeszanie, słabości Elementów i stamina), tłumaczenie ustawień, instalator 1.5 bez CrossFix i osobnego ChronoAuto, kompilacja Windows i testy na grze. Uwaga: GitHub może wymagać jednorazowego włączenia Actions dla forka; workflow nie został jeszcze uruchomiony na GitHubie.
