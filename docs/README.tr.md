# Strata: git geçmişini kaya katmanları gibi okuyun

Strata, bir git deposunun geçmişini tek dosyalık, çevrimdışı bir HTML raporuna dönüştürür: sağlık notu, risk noktaları, gizli bağımlılıklar, bilgi yoğunlaşması ve kod tabanının nasıl büyüdüğünü yeniden oynatan bir zaman makinesi.

Etkileşimli örnek: [demo-click.html](demo-click.html). Statik örnek rapor: [ornek-rapor.html](ornek-rapor.html).

## Öne çıkan özellikler

- **Sağlık skoru (A–F):** Ağırlıklı altı bileşenden oluşan 0–100 skor; her bileşenin açıklaması ve önerisi vardır. Ayrıntılar için [METRICS.md](METRICS.md).
- **Zaman makinesi:** Çeyreklik anlık görüntüler; bir kaydırıcı ve oynat düğmesi treemap'i zaman içinde canlandırır.
- **Modül drill-down:** Breadcrumb gezinmeli dizin treemap'i ve modüller arası bağımlılık.
- **Bilgi kaybı:** Ayrılmış yazarlar, onların hâlâ sahip olduğu kodun oranı ("terk edilmiş" kod) ve tek kişide toplanmış bilgi adacıkları.
- **Hata yoğunluğu:** Commit türlerinin zaman içindeki dağılımı (fix, feature, refactor vb.) ve düzeltme ağırlıklı dosyaların risk tablosu.
- **Girinti karmaşıklığı:** Dilden bağımsız, girinti derinliğine dayalı karmaşıklık. Sürüm 2, bunu değişim sıklığıyla çarparak hotspot sıralar; her dosya için bir eğilim çizgisi vardır.
- **Komut paleti ve dosya çekmecesi:** Ctrl/Cmd+K ile dosya, yazar ve modül arama; yan çekmecede dosyanın sparkline grafiği, sahipleri, bağlı dosyaları, düzeltme oranı ve yaşı.
- **Çağlar (Strata), Erozyon (hotspot), Fay hatları (coupling), Temel kaya (bus factor), Fosiller (satır yaşları), Nabız (haftanın günü × saat ısı haritası) ve Hikâye** (otomatik üretilen anlatı).
- **CI kapısı:** Bir eşik karşılanmazsa `strata check` 1 ile çıkar. Bileşik bir GitHub Action, adım özetini yazar ve raporu yükler.
- **Karşılaştırma:** İki JSON raporu arasındaki farkı bağımsız bir HTML sayfası veya Markdown olarak verir.
- **Rozet:** Sağlık, bus factor veya terk edilmiş kod için shields tarzı SVG; dış istek yapmaz.
- **Dışa aktarma:** HTML, JSON, Markdown ve bölüm başına bir CSV dosyası.
- **Önbellek:** Commit günlüğü depo başına önbelleğe alınır; HEAD ilerlediğinde yalnızca yeni commit'ler okunur.
- **Kimlik yönetimi:** `.mailmap`, yapılandırılmış takma adlar ve bot filtresi (dependabot, renovate ve benzerleri).

## Hızlı başlangıç

Python 3.10 veya daha yeni bir sürüm ve `PATH` üzerinde `git` gerekir. Strata çalışma zamanında hiçbir bağımlılık kullanmaz.

```bash
git clone <bu-deponun-adresi> strata
cd strata
pipx install .          # veya: pip install .

cd /path/to/your/repo
strata . -o strata-report.html --open
strata check . --fail-under 70
```

`strata check`, `RESULT: PASS` ya da `RESULT: FAIL` yazar; sağlık skoru 70'in altındaysa 1 ile çıkar.

## Komutlar

`strata REPO`, `strata report REPO` ile aynıdır; mevcut betikler çalışmaya devam eder.

| Komut | Amaç |
|---|---|
| `report` | Depoyu analiz eder; HTML raporu, JSON, Markdown ve CSV yazar (varsayılan) |
| `check` | CI kapısı: eşikler karşılanmazsa 1 ile çıkar |
| `compare` | İki `--json` çıktısı arasındaki farkı verir |
| `badge` | Shields tarzı bir SVG rozeti yazar |

Aşağıdaki seçenek listeleri `strata <komut> --help` çıktısının aynısıdır.

<details>
<summary><code>strata --help</code></summary>

```text
usage: strata [-h] [--version] {report,check,compare,badge} ...

Strata: read git history like rock layers.

positional arguments:
  {report,check,compare,badge}
    report              analyse a repo and write reports (default)
    check               CI gate: exit 1 when thresholds are not met
    compare             delta between two --json outputs
    badge               write a shields-style SVG badge

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
```

</details>

### report

<details>
<summary><code>strata report --help</code></summary>

```text
usage: strata report [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                     [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                     [--path SUBDIR] [--include-bots] [--no-cache]
                     [--config PATH] [--quiet] [-o OUTPUT]
                     [--format {html,json,md}] [--json PATH]
                     [--markdown OUT.md] [--csv DIR] [--open] [--version]
                     [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  -o, --output OUTPUT   HTML report path (default: strata-report.html when
                        --format html)
  --format {html,json,md}
                        primary output: html -> -o file; json/md -> stdout
                        unless --json/--markdown given
  --json PATH           also write raw analysis data as JSON ('-' = stdout)
  --markdown OUT.md     also write a GitHub-flavoured markdown summary ('-' =
                        stdout, or $GITHUB_STEP_SUMMARY if set)
  --csv DIR             also write one CSV per section into DIR
  --open                open the report in the default browser
  --version             show program's version number and exit
```

</details>

Çıkış kodları: başarıda `0`, hatalarda (git yok, depo değil, commit yok) `2`, kesintide `130`.

Örnekler:

```bash
strata . -o report.html --since 2024-01-01 --lang en --open
strata ~/src/big-project --max-commits 5000 --no-blame --json data.json
strata . --format md > summary.md
strata . --csv ./csv --json data.json -o report.html
```

### check

<details>
<summary><code>strata check --help</code></summary>

```text
usage: strata check [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                    [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                    [--path SUBDIR] [--include-bots] [--no-cache]
                    [--config PATH] [--quiet] [--from REPORT.json]
                    [--fail-under N] [--min-bus-factor N]
                    [--max-abandoned-ratio F] [--format {text,json}]
                    [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  --from REPORT.json    use an existing --json output instead of analysing
  --fail-under N        minimum health score (0-100)
  --min-bus-factor N    minimum bus factor
  --max-abandoned-ratio F
                        maximum abandoned-code ratio (0-1)
  --format {text,json}
```

</details>

Eşikler komut satırından ya da `.strata.toml` dosyasının `[thresholds]` tablosundan gelir; bayrak dosyadaki değeri ezer. Hiç eşik yoksa `check` geçer ve bunu belirtir. `--format json`, `passed`, `health`, `checks` ve `failures` alanlarını yazar. Var olan bir raporu yeniden analiz etmeden denetlemek için `strata check --from data.json --fail-under 70` kullanın.

### compare

<details>
<summary><code>strata compare --help</code></summary>

```text
usage: strata compare [-h] [-o diff.html] [--markdown OUT.md] [--lang {tr,en}]
                      A.json B.json

positional arguments:
  A.json
  B.json

options:
  -h, --help            show this help message and exit
  -o, --output diff.html
                        write a standalone HTML page
  --markdown OUT.md     write markdown ('-' = stdout)
  --lang {tr,en}
```

</details>

```bash
strata . --format json --quiet > before.json
strata . --format json --quiet > after.json
strata compare before.json after.json -o diff.html
strata compare before.json after.json --markdown -
```

`-o` ya da `--markdown` verilmezse `compare` Markdown çıktısını standart çıktıya yazar.

### badge

<details>
<summary><code>strata badge --help</code></summary>

```text
usage: strata badge [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                    [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                    [--path SUBDIR] [--include-bots] [--no-cache]
                    [--config PATH] [--quiet] [--from REPORT.json] [-o OUTPUT]
                    [--metric {health,bus-factor,abandoned}]
                    [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  --from REPORT.json    use an existing --json output
  -o, --output OUTPUT   SVG path ('-' = stdout)
  --metric {health,bus-factor,abandoned}
```

</details>

```bash
strata badge . -o health.svg
strata badge . --metric bus-factor -o bus.svg
```

Metrikler: `health` skor ve notu, `bus-factor` bus factor değerini, `abandoned` terk edilmiş kod yüzdesini gösterir.

## Yapılandırma: `.strata.toml`

`--config PATH` verilmezse Strata `<repo>/.strata.toml` dosyasını okur. Komut satırındaki listeler (`--exclude`, `--include`) dosyadaki listenin yerini alır, ona eklenmez.

```toml
# Analiz edilecek ya da hariç tutulacak dosyalar
exclude = ["docs/**", "*.snap", "generated/**"]
include = []                 # boş değilse yalnızca bu desenler analiz edilir
path = ""                    # monorepo: tek bir alt dizin, ör. "services/api"

lang = "en"                  # "en" ya da "tr"
include_bots = false         # dependabot, renovate ve benzeri commit'leri tut
cache = true                 # commit günlüğü önbelleğini oku/yaz
use_default_excludes = true  # yerleşik lock, vendor ve küçültülmüş dosya desenleri

[aliases]
# İkinci bir ad ya da e-postayı asıl yazar adına bağlayın
"jdoe" = "Jane Doe"
"jane@oldmail.example" = "Jane Doe"

[thresholds]
fail_under = 70              # `strata check` için asgari sağlık skoru
min_bus_factor = 2
max_abandoned_ratio = 0.25   # 0 ile 1 arası
inactive_days = 180          # bir yazarın ayrılmış sayılması için commit yapmadığı gün sayısı
```

- `include`, yerleşik varsayılan hariç tutmaları ezen bir beyaz listedir; ama kendi `exclude` desenlerinizi ezmez.
- `path`, analizi bir alt dizinle sınırlar ve `--path` ile aynıdır.
- `.mailmap` git tarafından otomatik uygulanır. `aliases` bunun üzerine uygulanır.

## Sürekli entegrasyon

`actions/checkout` adımında `fetch-depth: 0` kullanın. Sığ klonda geçmiş çok az olur; zaman makinesi, fay hatları ve fosiller yanlış hesaplanır.

### GitHub Action

Deponun kökünde bileşik bir action (`action.yml`) bulunur.

| Girdi | Varsayılan | Açıklama |
|---|---|---|
| `path` | `.` | Analiz edilecek depo yolu |
| `lang` | `en` | Rapor dili: `en` ya da `tr` |
| `fail-under` | boş | Ayarlanırsa, sağlık skoru bu değerin altındaysa `strata check` işi başarısız kılar |
| `output` | `strata-report.html` | HTML rapor yolu |

```yaml
name: Strata
on: [push, pull_request]

jobs:
  strata:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: atg06/strata@v2
        with:
          fail-under: "70"
```

Action, Strata'yı `pip` ile kurar; Markdown özetini `$GITHUB_STEP_SUMMARY` dosyasına yazar; `fail-under` ayarlıysa kapıyı çalıştırır ve HTML raporu `strata-report` adlı bir artifact olarak yükler. Kapı başarısız olsa bile yükleme çalışır. Bu deponun kendi action kullanımını gösteren çalışan bir örnek [.github/workflows/strata-demo.yml](../.github/workflows/strata-demo.yml) dosyasındadır.

### Action kullanmadan düz iş akışı

```yaml
name: Strata
on: [push, pull_request]

jobs:
  strata:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install "git+https://github.com/atg06/strata.git"
      - run: strata . --quiet -o strata-report.html --markdown -
      - run: strata check . --fail-under 70 --min-bus-factor 2 --quiet
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: strata-report
          path: strata-report.html
```

## Gizlilik

- Strata hiçbir ağ isteği yapmaz. Depoyu yerel `git` komutlarıyla okur ve her şeyi bellekte hesaplar.
- HTML raporda dış URL, uzaktan yüklenen betik veya izleme yoktur.
- Commit günlüğü önbelleği depo dışında, `~/.cache/strata/<repo-hash>/` altında tutulur (her platformda giriş dizininizdeki `.cache/strata` klasörü). Başka bir klasör seçmek için `STRATA_CACHE_DIR` ayarlayın; atlamak için `--no-cache` verin. Önbellekte commit verisi (yazar adları ve e-postaları, commit mesajları) bulunur; bu yüzden onu deponun kendisi gibi değerlendirin.

## Metriklere bakış

| Metrik | Yanıtladığı soru |
|---|---|
| Sağlık (A–F) | Kod tabanı genel olarak ne kadar sağlıklı? Altı ağırlıklı bileşen |
| Çağlar (Strata) | Projeyi hangi etkinlik dönemleri ve iş türleri şekillendirdi? |
| Erozyon (hotspot) | En çok değişen ve en karmaşık dosyalar hangileri? Hatalar genellikle orada toplanır |
| Fay hatları (coupling) | Kodda görünür bir bağ olmadan hangi dosyalar birlikte değişiyor? |
| Temel kaya (bus factor) | Hayatta kalan dosyaların yarısından fazlasını kaç kişi tutuyor? |
| Fosiller | Hayatta kalan satırlar ne kadar eski, en eski satırları hangi dosyalar taşıyor? |
| Nabız | Ekip hangi gün ve saatlerde commit atıyor? |
| Bilgi kaybı | Yaşayan kodun ne kadarı ayrılmış yazarlara ait? |
| Hata yoğunluğu | Hangi dosyalara düzeltme commit'leri yığılıyor ve commit türlerinin karışımı nasıl değişiyor? |

Formüller, eşikler, sınırlamalar ve kaynaklar [METRICS.md](METRICS.md) dosyasındadır. İç tasarım [ARCHITECTURE.md](ARCHITECTURE.md) dosyasında anlatılır.

## Yol haritası

- Dil farkında bağımlılık: dosyaları yalnızca ortak commit'lere göre değil, import grafiğine göre gruplama
- Rapor içinde yazar bazlı drill-down sayfaları
- GitHub Action'dan pull request yorumları
- Git URL'si olmadan `pip install strata-git` çalışsın diye PyPI'a yayın

## Katkı

Katkılar memnuniyetle karşılanır. Lütfen önce [CONTRIBUTING.md](../CONTRIBUTING.md) ve [Davranış Kuralları](../CODE_OF_CONDUCT.md) dosyalarını okuyun.

Testleri yerelde çalıştırmak için:

```bash
pip install -e . pytest
pytest -q
```

## Belgeler

- İngilizce README: [README.md](../README.md)
- Metrikler: [METRICS.md](METRICS.md)
- Mimari: [ARCHITECTURE.md](ARCHITECTURE.md)
- Değişiklik günlüğü: [CHANGELOG.md](../CHANGELOG.md)

## Lisans

Strata, [Apache-2.0 Lisansı](../LICENSE) ile yayımlanmıştır.
