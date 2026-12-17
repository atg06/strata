/* ===== 00 metinler (TR / EN) — her anahtar tek satırda, iki dil yan yana ===== */
(function(){
/* kabuk */
L('eyebrow','Kod tabanı biyografisi','Codebase biography');
L('skip','İçeriğe geç','Skip to content');
L('theme_aria','Koyu/açık temayı değiştir','Toggle dark/light theme');L('theme_dark','Koyu','Dark');L('theme_light','Açık','Light');
L('cmd_btn','Ara','Search');L('cmd_aria','Komut paleti: dosya, yazar, modül, bölüm ara','Command palette: search files, authors, modules, sections');
L('help_aria','Klavye kısayolları','Keyboard shortcuts');
L('hero_aria','Katmanlı toprak kesiti illüstrasyonu','Layered soil cross-section illustration');
L('foot','Strata ile üretildi — tek dosya, internetsiz, bağımlılıksız.','Made with Strata — single file, offline, zero dependencies.');
L('health_chip','Sağlık notu · {score}/100','Health grade · {score}/100');
/* gezinme + başlıklar */
L('nav_health','Sağlık','Health');L('nav_story','Hikâye','Story');L('nav_layers','Katmanlar','Layers');L('nav_eras','Çağlar','Eras');
L('nav_timemachine','Zaman makinesi','Time machine');L('nav_modules','Modüller','Modules');L('nav_erosion','Erozyon','Erosion');L('nav_complexity','Karmaşıklık','Complexity');
L('nav_faults','Fay hatları','Fault lines');L('nav_bedrock','Ana kaya','Bedrock');L('nav_knowledge','Bilgi kaybı','Knowledge loss');L('nav_defects','Hata yoğunluğu','Defects');
L('nav_fossils','Fosiller','Fossils');L('nav_pulse','Nabız','Pulse');
L('h_health','Sağlık','Health');L('h_story','Hikâye','Story');L('h_layers','Katmanlar','Layers');L('h_eras','Çağlar','Eras');
L('h_timemachine','Zaman makinesi','Time machine');L('h_modules','Modüller','Modules');L('h_erosion','Erozyon','Erosion');L('h_complexity','Karmaşıklık','Complexity');
L('h_faults','Fay hatları','Fault lines');L('h_bedrock','Ana kaya','Bedrock');L('h_knowledge','Bilgi kaybı','Knowledge loss');L('h_defects','Hata yoğunluğu','Defect density');
L('h_fossils','Fosiller','Fossils');L('h_pulse','Nabız','Pulse');
L('l_health','Altı bileşenden hesaplanan genel sağlık notu; her kart neyin neden düşük olduğunu ve ne yapılabileceğini söyler.','An overall health grade built from six components; each card says what is low, why, and what to do about it.');
L('l_story','Geçmişin otomatik özeti.','An automatic summary of the past.');
L('l_layers','Bugün hayatta olan satırlar hangi yılın tortusu? En eski yıl en altta, koyu kaya; en yeni yıl üstte, açık kum.','Which year laid down the lines that survive today? Oldest year at the bottom as dark rock, newest on top as pale sand.');
L('l_eras','Aktivite yoğunluğuna ve sessiz dönemlere göre ayrılan tarihsel çağlar; üstte haftalık commit eğrisi.','Historical eras split by activity intensity and quiet gaps, with the weekly commit curve above.');
L('l_timemachine','Çeyreklik anlık görüntüler arasında gezin: alan = satır sayısı, renk = dosyanın sahibi. Oynat, kaydır ya da ←/→ kullan.','Travel through quarterly snapshots: area = line count, colour = file owner. Play, scrub, or use ←/→.');
L('l_modules','Dizin ağacı: bir kutuya tıklayıp alt dizine inin. Rengi hotspot, sahiplik, yaş ya da bus factor’e göre değiştirin.','The directory tree: click a box to drill into it. Recolour by hotspot, ownership, age or bus factor.');
L('l_erosion','En çok değişen ve en büyük dosyalar. Alan = satır sayısı, renk = erozyon skoru. Bir dosyaya tıklayınca ayrıntıları açılır.','The most changed and largest files. Area = line count, colour = erosion score. Click a file for details.');
L('l_complexity','Girinti karmaşıklığının en çok değişen 15 dosyada zaman içindeki seyri; yükselen çizgi, kodun zorlaştığını gösterir.','How indentation complexity evolved in the 15 hottest files; a rising line means the code is getting harder to read.');
L('l_faults','Birlikte değişme eğilimi olan dosyalar. Kalınlık = birlikte değişme sayısı. Bir dosyanın üzerine gelin, tıklayınca ayrıntı açılır.','Files that tend to change together. Thickness = times changed together. Hover a file; click to open its details.');
L('l_bedrock','Bilginin kimde toplandığı: bus factor, yazar payları ve dosya sahipliği.','Where the knowledge lives: bus factor, author shares and file ownership.');
L('l_knowledge','Kim ayrıldı, geride hangi kod yetim kaldı, hangi modülün bilgisi tek kişide? Bir yazar seçip bilgi haritasına bakın.','Who left, which code was orphaned, and which modules depend on one person? Pick an author to see their knowledge map.');
L('l_defects','Commit türlerinin çeyrek bazında dağılımı, hata düzeltme oranının seyri ve düzeltmelerle en çok anılan dosyalar.','Commit types per quarter, the fix-ratio trend, and the files most associated with fixes.');
L('l_fossils','Hâlâ yaşayan en eski satırları barındıran dosyalar.','Files holding the oldest lines that are still alive.');
L('l_pulse','Haftanın günü ve saate göre commit yoğunluğu.','Commit intensity by weekday and hour.');
/* genel */
L('commits','commit','commits');L('authors','yazar','authors');L('files','dosya','files');L('lines','satır','lines');L('version','Sürüm','Version');
L('empty','Bu bölüm için veri yok.','No data for this section.');L('nomatch','Eşleşme yok','No matches');L('render_err','Bu bölüm çizilemedi.','This section could not be drawn.');
L('busfactor','Bus factor','Bus factor');L('bf_bad','Kritik','Critical');L('bf_warn','Dikkat','Caution');L('bf_good','Sağlıklı','Healthy');
L('bf_bad_t','Bilginin büyük kısmı tek kişide. Biri ayrılırsa proje ciddi risk altında.','Most of the knowledge sits with one person. If they leave, the project is at serious risk.');
L('bf_warn_t','Bilgi çok az kişide toplanmış. Sahipliği yaymak iyi olur.','Knowledge is concentrated in very few people. Spreading ownership would help.');
L('bf_good_t','Bilgi yeterince dağılmış durumda.','Knowledge is reasonably well distributed.');
L('authors_h','Yazar payları','Author shares');L('files_h','Dosya sahipliği','File ownership');L('search','Ara…','Search…');L('search_aria','Tabloda ara','Search the table');
L('path','Dosya','File');L('owner','Sahip','Owner');L('share','Pay','Share');L('oldest','En eski satır','Oldest line');L('median','Medyan yaş (gün)','Median age (days)');L('age','Yaş','Age');
L('churn','Değişim','Churn');L('score','Skor','Score');L('lines_c','Satır','Lines');L('files_c','Dosya','Files');L('commits_c','Commit','Commits');L('authors_c','Yazar','Authors');
L('together','Birlikte','Together');L('confidence','Güven','Confidence');L('intensity','Yoğunluk','Intensity');L('range_','Aralık','Range');
L('total','Toplam','Total');L('week','Hafta','Week');L('added','Eklenen','Added');L('deleted','Silinen','Deleted');L('files_owned','Sahip olduğu dosya','Files owned');
L('days',['Pzt','Sal','Çar','Per','Cum','Cmt','Paz'],['Mon','Tue','Wed','Thu','Fri','Sat','Sun']);L('day','Gün','Day');L('pulse_c','commit','commits');
L('low','düşük','low');L('high','yüksek','high');L('top_dirs','Dizinler','Directories');L('date','Tarih','Date');L('era','Çağ','Era');L('dominant','Baskın tür','Dominant type');
L('prev','Önceki','Previous');L('next','Sonraki','Next');L('close','Kapat','Close');L('back','Geri','Back');L('details','Ayrıntılar','Details');L('other','Diğer','Other');
L('trend','Eğilim','Trend');L('first','İlk','First');L('last','Son','Last');L('status','Durum','Status');L('module','Modül','Module');L('author','Yazar','Author');L('show','Göster','Show');
L('period','Dönem','Period');L('legend','Gösterge','Legend');L('view','Görünüm','View');L('click_open','Tıklayınca dosya ayrıntısı açılır.','Click to open file details.');L('open_file','dosya ayrıntısını aç','open file details');
L('kind','Tür','Kind');L('kind_filter','Dosya türü','File kind');L('kind_all','Tümü','All');L('kind_code','Kod','Code');L('kind_test','Test','Test');L('kind_docs','Doküman','Docs');L('kind_config','Yapılandırma','Config');L('kind_other','Diğer','Other');
L('days_u','gün','days');L('months_u','ay','months');L('years_u','yıl','years');L('pp','puan','pp');L('value','Değer','Value');
/* sağlık */
L('grade_A','Çok sağlıklı','Excellent health');L('grade_B','Sağlıklı','Healthy');L('grade_C','Orta — dikkat gerekiyor','Fair — needs attention');L('grade_D','Zayıf','Weak');L('grade_F','Kritik','Critical');
L('gauge_aria','Genel sağlık skoru {score}/100, not {grade}','Overall health score {score}/100, grade {grade}');L('scale_aria','Not ölçeği A (en iyi) – F (en kötü)','Grade scale A (best) to F (worst)');
L('weakest','En zayıf halkalar','Weakest links');L('weakest_link','EN ZAYIF','WEAKEST');L('weight','Ağırlık','Weight');L('advice','Öneri','Advice');L('loss','Skordan kaybettirdiği puan','Points lost from the score');L('component','Bileşen','Component');
L('hc_bus_factor','Bus factor','Bus factor');L('hc_abandonment','Terk edilme','Abandonment');L('hc_hotspot_concentration','Hotspot yoğunlaşması','Hotspot concentration');
L('hc_fix_trend','Hata düzeltme trendi','Fix trend');L('hc_coupling_density','Bağımlılık yoğunluğu','Coupling density');L('hc_complexity','Karmaşıklık','Complexity');
/* v1 grafik metinleri */
L('treemap_aria','Erozyon hotspot ağaç haritası','Erosion hotspot treemap');L('layers_aria','Yıllara göre yığılmış alan grafiği','Stacked area chart by year');
L('eras_aria','Çağlar zaman çizelgesi','Eras timeline');L('faults_aria','Dosya değişim bağı çember diyagramı','Co-change chord diagram of files');L('pulse_aria','Haftanın günü ve saate göre ısı haritası','Heat map by weekday and hour');
L('bars_aria','Yazar payları çubuk grafiği','Author share bar chart');
/* erozyon */
L('v_treemap','Ağaç haritası','Treemap');L('v_scatter','Dağılım (churn × karmaşıklık)','Scatter (churn × complexity)');L('log_axis','Log eksen','Log axis');
L('top_scores','En yüksek skorlar','Highest scores');L('score_note_v2','Skor = normalize(churn) × normalize(girinti karmaşıklığı); 100 en riskli.','Score = normalised churn × normalised indentation complexity; 100 is riskiest.');
L('score_note_v1','Skor, değişim ve boyuttan hesaplanır; 100 en riskli.','Score derives from churn and size; 100 is riskiest.');
L('complexity_total','Karmaşıklık (toplam)','Complexity (total)');L('scatter_aria','Churn ve karmaşıklık dağılım grafiği','Churn versus complexity scatter plot');
L('scatter_note','Daire boyutu = satır sayısı, renk = skor; kesik çizgiler ortancadır.','Circle size = lines, colour = score; dashed lines are medians.');L('risk_quadrant','Yüksek churn + yüksek karmaşıklık','High churn + high complexity');
/* modüller */
L('m_hotspot','Hotspot','Hotspot');L('m_owner','Sahiplik','Ownership');L('m_age','Yaş','Age');L('m_bus','Bus factor','Bus factor');L('color_mode','Renk modu','Colour mode');
L('drill_hint','Bir kutuya tıklayarak alt dizine inin.','Click a box to drill into the directory.');L('drill_in','alt dizine in','drill in');L('up','Yukarı','Up');L('breadcrumb','Dizin yolu','Directory path');
L('own_files','(bu dizindeki dosyalar)','(files in this directory)');L('modules_aria','Modül ağaç haritası','Module treemap');L('hotspot','Hotspot','Hotspot');L('top_files','Öne çıkan dosyalar','Notable files');
L('new','yeni','newer');L('old','eski','older');L('bus1','Bus factor 1','Bus factor 1');L('bus2','Bus factor 2','Bus factor 2');L('bus3','Bus factor ≥ 3','Bus factor ≥ 3');
L('mcoup_h','Modüller arası bağ','Module coupling');L('mcoup_aria','Modül-arası coupling çember diyagramı','Module coupling chord diagram');L('mcoup_note','Kalınlık = birlikte değişme; modüle tıklayarak oraya inin.','Thickness = co-changes; click a module to drill into it.');
/* zaman makinesi */
L('total_lines','Toplam satır','Total lines');L('active_authors','Aktif yazar','Active authors');L('partial_q','kısmi çeyrek / partial quarter','kısmi çeyrek / partial quarter');L('play','Oynat','Play');L('pause','Duraklat','Pause');L('speed','Hız','Speed');
L('tm_slider','Zaman kaydırıcısı','Time slider');L('prev_q','Önceki çeyrek','Previous quarter');L('next_q','Sonraki çeyrek','Next quarter');
L('tm_aria','Zaman makinesi dosya ağaç haritası','Time machine file treemap');L('tm_chart_aria','Zaman içinde toplam satır sayısı','Total line count over time');
L('arrows_hint','← / → ile çeyrek çeyrek ilerleyin','Step quarter by quarter with ← / →');L('owner_legend','Sahip renkleri; birine tıklayıp vurgulayın','Owner colours; click one to highlight');
L('tm_note','Sahip renkleri ilk 10 yazar için sabittir; kalanlar “diğer”. En çok satıra sahip ilk 200 dosya gösterilir.','Owner colours are fixed for the top 10 authors; the rest are “other”. Only the 200 largest files per snapshot are shown.');
/* bilgi kaybı */
L('abandoned','terk edilmiş','abandoned');L('authors_active','aktif yazar','active authors');L('authors_gone','ayrılan yazar','departed authors');L('aband_files','terk edilmiş dosya','abandoned files');L('islands','bilgi adacığı','knowledge islands');
L('aband_aria','Yaşayan kodun %{p} kadarı ayrılmış yazarlara ait','{p}% of living code belongs to departed authors');
L('aband_def','Terk edilmiş kod: sahibi ayrılmış (180+ gün sessiz) bir yazar olan yaşayan satırlar.','Abandoned code: living lines whose owner has gone quiet (180+ days).');
L('atl_h','Yazar zaman çizelgesi','Author timeline');L('atl_aria','Yazarların ilk–son commit aralıkları','Authors’ first-to-last commit ranges');L('atl_note','Çubuk = ilk → son commit; satır sahipliğine göre sıralı.','Bar = first → last commit; ordered by lines owned.');
L('st_active','aktif','active');L('st_gone','ayrıldı','departed');L('lines_owned','Sahip olduğu satır','Lines owned');
L('aband_h','Terk edilmiş dosyalar','Abandoned files');L('aband_help','Sahibi ayrılmış, hâlâ yaşayan dosyalar. Yeni bir sahip atayın.','Living files whose owner has left. Assign them a new owner.');L('last_touch','Son dokunuş','Last touched');
L('islands_h','Bilgi adacıkları','Knowledge islands');L('islands_help','Bilgisi neredeyse tek kişide olan modüller.','Modules whose knowledge sits with essentially one person.');
L('onboard','{owner} ile eşli çalışma / kod incelemesi önerilir.','Pair-work or code review with {owner} is recommended.');L('show_module','Modülde göster','Show in modules');
L('map_h','Yazar bilgi haritası','Author knowledge map');L('map_help','Seçilen yazarın bilgisinin modüllere dağılımı.','How the selected author’s knowledge spreads across modules.');L('pick_author','Yazar seç','Pick an author');L('no_map','Bu yazar için modül payı verisi yok.','No module-share data for this author.');
L('author_map','Bilgi haritası','Knowledge map');
/* hata yoğunluğu */
L('ty_fix','Düzeltme (fix)','Fix');L('ty_feature','Özellik (feat)','Feature (feat)');L('ty_refactor','Refactor','Refactor');L('ty_docs','Doküman','Docs');L('ty_test','Test','Test');L('ty_chore','Bakım (chore)','Chore');L('ty_other','Diğer','Other');
L('types_h','Çeyreklik commit türleri','Commit types per quarter');L('types_aria','Çeyreklik commit türü yığılmış sütun grafiği','Stacked column chart of commit types per quarter');
L('fixtrend_h','Hata düzeltme oranı trendi','Fix-ratio trend');L('fixtrend_aria','Çeyreklik hata düzeltme oranı çizgi grafiği','Line chart of the quarterly fix ratio');
L('fix_ratio','Düzeltme oranı','Fix ratio');L('moving_avg','4 çeyrek ortalama','4-quarter average');L('overall','Genel','Overall');L('fix_note','Yükselen çizgi, kalitenin düştüğünü gösterebilir.','A rising line can signal falling quality.');
L('risk_h','Risk tablosu','Risk table');L('risk_help','Sık düzeltilen ve sık değişen dosyalar öne çıkar (risk 0–100).','Frequently fixed and frequently changed files rank first (risk 0–100).');L('fix_commits','Düzeltme commit','Fix commits');L('risk','Risk','Risk');
/* karmaşıklık */
L('metric','Ölçüt','Metric');L('cx_total','Toplam','Total');L('cx_mean','Ortalama girinti','Mean indent');L('cx_max','En derin','Deepest');L('scale','Ölçek','Scale');L('scale_own','Ayrı','Own');L('scale_shared','Ortak','Shared');
L('cx_hint','Kırmızı = zamanla artan karmaşıklık; karta tıklayın.','Red = complexity rising over time; click a card.');L('cx_table_h','En karmaşık dosyalar','Most complex files');
L('cx_def','Karmaşıklık = satırların girinti derinliği toplamı (Tornhill yöntemi); dilden bağımsızdır.','Complexity = sum of line indentation depth (Tornhill method); language-independent.');
/* çekmece */
L('copy_link','Bağlantıyı kopyala','Copy link');L('abandoned_file','Terk edilmiş','Abandoned');L('fossil_file','Fosil','Fossil');L('owner_gone','Sahibi ayrıldı','Owner departed');L('risky','Yüksek risk','High risk');
L('no_file_data','Bu dosya için ayrıntılı veri yok.','No detailed data for this file.');L('metrics','Ölçümler','Metrics');L('score_v2','Skor (v2)','Score (v2)');L('score_v1','Skor (v1)','Score (v1)');
L('trends','Eğilimler','Trends');L('tr_lines','Satır sayısı','Line count');L('tr_cx','Karmaşıklık','Complexity');L('owner_share_note','Sahibin payı %{p}; toplam {a} yazar.','Owner share {p}%; {a} authors in total.');
L('owner_hist','Sahiplik geçmişi (çeyrekler)','Ownership history (quarters)');L('coupling','Birlikte değişenler','Changes together with');L('fixes','Hata düzeltmeleri','Fixes');L('abandoned_h','Terk durumu','Abandonment');
L('aband_adv','Bu dosyaya yeni bir sahip atayın ve bilgi aktarımı yapın.','Assign a new owner and run a knowledge-transfer session.');
/* palet + yardım */
L('pal_ph','Dosya, yazar, modül ya da bölüm ara…','Search files, authors, modules or sections…');L('pal_results','Arama sonuçları','Search results');L('pal_nav','gezin','navigate');L('pal_go','git','go');
L('pt_section','Bölüm','Section');L('pt_file','Dosya','File');L('pt_author','Yazar','Author');L('pt_module','Modül','Module');
L('help_h','Klavye kısayolları','Keyboard shortcuts');L('sc_palette','Komut paleti','Command palette');L('sc_search','Ara (palet)','Search (palette)');L('sc_help','Bu yardım','This help');L('sc_close','Pencere / çekmeceyi kapat','Close dialog / drawer');
L('sc_time','Zaman makinesi: önceki / sonraki çeyrek','Time machine: previous / next quarter');L('sc_open','Seçileni aç','Open selected');L('sc_goto','Bölüme git (önce g, sonra harf)','Go to section (press g, then a letter)');
L('help_note','İpucu: URL’ye #file=yol/dosya.py, #section=defects veya #author=ad ekleyerek doğrudan bağlantı verin.','Tip: share deep links with #file=path/to/file.py, #section=defects or #author=name.');
})();
