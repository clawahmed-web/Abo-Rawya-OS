# أبو راوية أو إس — مصفوفة المتطلبات مقابل الكود

**المرجع:** «Abo Rawya OS — وثيقة الرؤية الشاملة والمتطلبات وخطة التطوير»، ١٦ صفحة،
بصمة SHA-256 `034c7784562e1d9a63887af0744f12ce061744a99a41adb42cd5f022c76458c0`.
الملف في المستودع: `docs/Abo_Rawya_OS_Full_Product_Roadmap_2026-12-27.pdf`.

**نقطة القياس:** `main` عند `093b9be` (دمج P191، ٢٧ ديسمبر ٢٠٢٦). الحالة تُقرأ من
الكود الموجود فعلًا، لا من الخطة.

**دليل القياس (عدد الملفات عند `093b9be`):** `config/includes.chroot/` ٢٥٣ ملفًا، منها ١٠٠
وحدة بايثون في `usr/lib/abo-rawya`؛ `scripts/` (بناء، بوابة خصوصية، تحقق الحمولة،
مانيفست)؛ `tests/` ١٧٥ ملفًا؛ و`docs/` ٣٧ ملفًا (٣٩ على `main` بعد إضافة ملفَي الخريطة).

**الإجمالي: ١٤٥ بندًا — ٣٩ منفّذ، ٨١ جزئي، ٩ مش بدأ، ١٦ حوكمة. المفتوح للتنفيذ: ٨٦.**

## ١. الملخص التنفيذي وحالة المشروع (ص.٢)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| مستودع مستقل باسم clawahmed-web/Abo-Rawya-OS | منفّذ | المستودع نفسه و`AGENTS.md` | ص.٢ |
| خارطة تطوير معتمدة من Patch 800 | حوكمة | `docs/ROADMAP_800.md` | ص.٢ |
| توثيق نقطة التقدم الحالية برقم الالتزام | حوكمة | `PROGRESS.md`، `HANDOVER.md` | ص.٢ |
| عدم اعتبار الدمج دليل جهوزية | حوكمة | `docs/QA_POLICY.md` | ص.٢ |

## ٢. الرؤية والهوية الأساسية (ص.٣)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| نظام Debian x86-64 مستقل بواجهة KDE Plasma | منفّذ | `config/` + `scripts/build.sh` | ص.٣ |
| تقديم تجربة أبو راوية فوق مكونات قياسية دون استبدالها | منفّذ | `usr/share/abo-rawya`، `usr/lib/abo-rawya` | ص.٣ |
| استقلال المستودع والإصدارات | منفّذ | `release/`، `.github/workflows/build-iso.yml` | ص.٣ |
| عدم تعديل أقراص المستخدم أو تقسيماته تلقائيًا | جزئي | `install_storage_preflight.py` | ص.٣ |
| عرض حالة كل برنامج: مثبت/غير متاح/مثبت معروف/غير معروف | جزئي | `package_inventory.py` | ص.٣ |
| تطبيق مسار تشغيل مستقل لكل برنامج | جزئي | `exe_route.py`، `launch_plan.py` | ص.٣ |
| عدم قراءة أو رفع أو حذف ملفات دون إجراء واضح وموافقة | جزئي | `trash.py`، `file_manager.py` | ص.٣ |
| سجل قابل للفحص مع إمكانية Rollback | جزئي | `navlog.py`، `checkpoint_manifest.py` | ص.٣ |
| ربط إثبات الإنجاز باختبار وSHA مستقل لكل Patch | حوكمة | `docs/QA_POLICY.md`، `tests/` | ص.٣ |

## ٣. المنصة الأساسية والإقلاع والتثبيت (ص.٤)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| Debian Live قابل للإعادة بمانيفست وحزم محددة | منفّذ | `scripts/build.sh`، `config/package-lists` | ص.٤ |
| KDE Plasma كسطح مكتب افتراضي مع SDDM وجلسات واضحة | منفّذ | `etc/sddm.conf.d/`، `docs/PLASMA_DESKTOP_DEFAULTS.md` | ص.٤ |
| ISO قابل للإقلاع بشاشة بدء وهوية أصلية | منفّذ | `usr/share/plymouth`، `splash.py`، `branding` tests | ص.٤ |
| دعم BIOS وUEFI وتوثيق OVMF واختبارات QEMU | منفّذ | `vm_firmware.py`، `tests/firmware_boot.py`، `tests/test_firmware.py` | ص.٤ |
| SHA256SUMS وmanifest يربط كل Artifact بالالتزام الذي بُني منه | منفّذ | `scripts/checkpoint_manifest.py`، `tests/test_iso_provenance.py` | ص.٤ |
| بناء محلي وبناء عبر GitHub Actions | منفّذ | `.github/workflows/build-iso.yml` | ص.٤ |
| مثبّت رسومي بخطوات لغة/منطقة/شبكة/قرص/ملف شخصي | جزئي | `install_profiles_ui.py`، `docs/INSTALLATION_MODES.md` | ص.٤ |
| وضع Live للتجربة دون تثبيت | منفّذ | الصورة الحية نفسها + `tests/qemu-live-smoke.sh` | ص.٤ |
| تثبيت Core صغيرة مع ملفات تعريف انتقائية | جزئي | `install_profiles.py`، `config/package-lists` | ص.٤ |
| عرض الحزم المثبتة والناقصة والتنزيلات المتوقعة | جزئي | `package_inventory.py`، `package_estimates.py` | ص.٤ |
| Dual Boot مستقل بكشف الأقراص وعرض الخطة قبل التنفيذ | مش بدأ | لا يوجد كود تقسيم | ص.٤ |
| فحص الطاقة والمساحة والنسخ الاحتياطي وUEFI قبل التثبيت | جزئي | `install_storage_preflight.py`، `vm_tpm.py` | ص.٤ |
| تسجيل خطة التثبيت ونتائجها ومنع التثبيت فوق النظام دون اختيار صريح | جزئي | `install_readiness.py`، `docs/INSTALL_READINESS.md` | ص.٤ |
| Recovery snapshots موثقة بحجم وتاريخ وسلامة | جزئي | `recovery_snapshots.py` (قراءة فقط، P187) | ص.٤ |
| استعادة النظام أو ملفاته إلى نقطة سابقة بعد فحص وتأكيد | مش بدأ | لا يوجد كود استعادة | ص.٤ |
| استعادة بعد انقطاع الطاقة أو فشل التحديث مع التحقق من SHA256 | جزئي | `installer_profile_store.py` (كتابة ذرية)، `docs/RECOVERY_SNAPSHOTS.md` | ص.٤ |
| حماية من symlinks ومسارات الخروج من الجذر | جزئي | `installer_profile_store.py`، `tests/test_installer_profile_store.py` | ص.٤ |
| سجل Snapshot لا يثبت نسخة صالحة إلا بعد فحص المحتوى والمانيفست | جزئي | `checkpoint_manifest.py --verify` | ص.٤ |

## ٤. ملفات التثبيت والتعريفات وجاهزية العتاد (ص.٥)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| Installer profiles قابلة للحفظ والاسترجاع والإصدار | منفّذ | `install_profiles.py`، `installer_profile_document.py` | ص.٥ |
| حفظ ذري: ملف مؤقت، fsync، ثم os.replace، ورفض الجذور والمسارات غير الآمنة | منفّذ | `installer_profile_store.py` (P191) | ص.٥ |
| فحص جاهزية موحّد بحالات ready / attention / blocked | منفّذ | `install_readiness.py` (P190) | ص.٥ |
| جرد PCI والأجهزة والتعريفات المرتبطة بقراءة معلومات النظام | منفّذ | `driver_inventory.py` (P189)، `docs/DRIVER_INVENTORY.md` | ص.٥ |
| فحص التخزين والذاكرة والمعالج وFirmware وTPM وSecure Boot | جزئي | `vm_firmware.py`، `vm_tpm.py`، `secure_boot_probe.c` | ص.٥ |
| قاعدة Hardware Compatibility مع إصدار BIOS والنواة | مش بدأ | لا يوجد كود تصنيف عتاد | ص.٥ |
| دعم NVIDIA وAMD وIntel وفق الحزم المتاحة دون ادعاء توافق RTX 3050 | جزئي | `package-lists`، `system_status.py` | ص.٥ |

## ٥. الأمان والخصوصية ومختبر الدفاع السيبراني (ص.٥)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| Security Center يوضح التحديثات والتعريفات والخدمات والجدار الناري | جزئي | `defense_lab_ui.py`، `system_status.py` | ص.٥ |
| تكامل ClamAV اختياري مع قواعد توقيع | جزئي | `docs/DEFENSIVE_LAB.md`، `defense_lab.py` | ص.٥ |
| مختبر Defensive Cybersecurity معزول عبر VM لاحقًا | جزئي | `defense_lab.py` (قواعد)، لا عزل VM | ص.٥ |
| تمرين SHA-256 بموافقة وحدود حجم | جزئي | `exe_identity.py`، `pe_inspect.py` | ص.٥ |
| مراجعة الملفات قبل فتحها عبر Wine أو VM وفحص النسخة الدقيقة | جزئي | `exe_scan.py`، `exe_review` UI | ص.٥ |
| أقل صلاحيات ممكنة وفصل مستخدم النظام عن أعمال الإدارة | جزئي | `usr/lib/abo-rawya` خدمات systemd محدودة | ص.٥ |
| عدم تشغيل أدوات خارجية أوامر غير موثوقة ولا مسح شبكات دون نطاق مصرح | حوكمة | `docs/QA_POLICY.md` | ص.٥ |

## ٦. Windows Bridge — تشغيل Windows اختياريًا (ص.٦)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| QEMU/KVM مع libvirt وإدارة الأقراص | منفّذ | `vm_create.py`، `vm_disk.py`، `libvirt_network.py` | ص.٦ |
| إنشاء QCOW2 مستقل دون المساس بنظام الملفات المستهدف | منفّذ | `vm_disk.py`، `tests/test_vm_disk.py` | ص.٦ |
| اختيار Windows ISO يدويًا وفحصه قبل الاستخدام | منفّذ | `vm_install_media.py`، `tests/test_vm_install_media.py` | ص.٦ |
| UEFI عبر OVMF وTPM 2.0 عبر swtpm دون فرض Secure Boot | منفّذ | `vm_firmware.py`، `vm_tpm.py` | ص.٦ |
| عرض XML قبل إنشاء VM وتأكيد منفصل | منفّذ | `vm_definition.py` | ص.٦ |
| إدارة الضيف: اختيار وبدء وإيقاف وإغلاق منظم | جزئي | `vm_resources.py`، `windows_vm.py` | ص.٦ |
| موارد مبدئية قابلة للتعديل مع حجز وقياس | جزئي | `vm_resources.py`، `package_estimates.py` | ص.٦ |
| NAT افتراضية فقط دون فتح وصول خارجي تلقائي | جزئي | `libvirt_network.py`، `docs/VM_GUEST_NETWORKING.md` | ص.٦ |
| تشخيص NIC وDHCP lease ومقارنة QEMU Guest Agent | منفّذ | `vm_dhcp_leases.py`، `vm_guest_agent_info.py`، `vm_network_diagnostic.py` | ص.٦ |
| فصل قراءة الإعدادات عن إثبات الاتصال | منفّذ | `vm_network_inspection.py`، `vm_network_compare.py` | ص.٦ |
| اختبار DNS وGateway وTLS داخل VM وتوثيق النتيجة | جزئي | `docs/VM_NETWORK_DIAGNOSTICS.md` | ص.٦ |
| تصدير JSON بموافقة وإخفاء UUID وMAC وعناوين IP | منفّذ | `vm_network_report_export.py`، `tests/test_vm_network_report_export.py` | ص.٦ |
| تجربة تطبيقات Windows في نافذة VM كأنها نوافذ محلية | مش بدأ | لا يوجد كود دمج نوافذ | ص.٦ |
| نقل EXE واحد بعد فحصه وموافقة المستخدم مع التحقق من SHA256 | جزئي | `exe_stage.py`، `exe_scan.py` | ص.٦ |
| مشاركة مجلدات أو Clipboard أو شبكة مضيف تلقائيًا | مش بدأ | لا يوجد كود مشاركة | ص.٦ |
| GPU passthrough أو تجاوز قيود الألعاب | مش بدأ | لا يوجد كود passthrough | ص.٦ |
| إدارة snapshots للضيف مع تحديد مساحة واستعادة | جزئي | `vm_disk.py`، `vm_readiness.py` | ص.٦ |

## ٧. طبقة التوافق Universal Runtime (ص.٧)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| تشغيل DEB وAppImage وتثبيت الحزم الأصلية | منفّذ | `package_inventory.py`، `launch_plan.py` | ص.٧ |
| Wine لتشغيل برامج Windows دون نظام كامل | جزئي | `wine_prefix.py`، `tests/qa-wine.sh` | ص.٧ |
| Proton/UMU لألعاب Steam مع إصدار DRM مستقل | جزئي | `proton_engine.py` | ص.٧ |
| ترجمة DirectX إلى Vulkan عبر DXVK/VKD3D | جزئي | `proton_engine.py` (إعداد المسار) | ص.٧ |
| تطبيقات Android على Linux عبر Waydroid | جزئي | `android_manager.py`، `android_session.py` | ص.٧ |
| Windows VM للألعاب التي لا تعمل بغيره | منفّذ | `windows_vm.py`، `vm_create.py` | ص.٧ |
| Runtime Inspector يعرض النوع والتوقيع والحجم وSHA256 | جزئي | `exe_identity.py`، `pe_inspect.py` | ص.٧ |
| اقتراح المسار الأفضل مع السبب وطلب تأكيد قبل التشغيل | جزئي | `exe_route.py`، `launch_plan.py` | ص.٧ |
| Prefix منفصل لكل تطبيق/لعبة مع نسخ احتياطي واستعادة | جزئي | `wine_prefix.py` | ص.٧ |
| إظهار Installed / Available / Missing / Unknown / Blocked | جزئي | `package_inventory.py` | ص.٧ |
| رفض تشغيل ملف تغيّر بعد الفحص وفحص hash قبل التشغيل | جزئي | `exe_scan.py`، `exe_identity.py` | ص.٧ |
| سجل تشغيل محلي يتيح إلغاء الصلاحيات وحذف بيانات التطبيق | جزئي | `navlog.py`، `app_data_reset.py` (جرد داخل مجلد التطبيق، موافقة صريحة، إزالة عبر السلة مش حذف، سطر للسجل) | ص.٧ |
| مصفوفة ألعاب أولوية (Genshin, Wuthering Waves, PUBG, …) | مش بدأ | لا يوجد كود قياس لكل لعبة | ص.٧ |
| قبول اللعبة بتثبيت رسمي وتشغيل فعلي وقياس FPS و1% low | حوكمة | `docs/GAME_COMPATIBILITY.md` | ص.٧ |

## ٨. سطح المكتب وتجربة المستخدم (ص.٨)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| Workspace مع قائمة تطبيقات وبحث وملفات وإعدادات | منفّذ | `home_layout.py`، `bubble.py`، `hub.py` | ص.٨ |
| Dock قابل للتخصيص مع إزالة وتثبيت ومؤشرات تشغيل | جزئي | `bubble_layout.py`، `favorites.py`، `dock_pins.py` (ترتيب المالك، تثبيت مرة واحدة، مؤشرات التشغيل) | ص.٨ |
| Top Bubble بشكل pill صغير يتوسع ويختصر | منفّذ | `bubble.py`، `island_windows.py`، `island_zoom.py` | ص.٨ |
| اختصارات Workspace وMascot Studio وRuntime وDesign وFiles | جزئي | `launch_plan.py`، `hub.py` | ص.٨ |
| مواضع متجاوبة مع أبعاد الشاشة ودعم شاشات متعددة | جزئي | `bubble_layout.py`، `collision.py`، `tests/test_narrow_layout.py` | ص.٨ |
| إعدادات شفافية وحجم واختصارات مع حفظ ذري وتراجع | جزئي | `theme_store.py`، `preferences.py` | ص.٨ |
| Design Studio: ألوان وخلفيات وخطوط وأيقونات وقوائم | جزئي | `theme_editor.py`، `themes.py` | ص.٨ |
| ١٠٠ قالب وظيفي مختلف وقابل للتخصيص | جزئي | `theme_store.py` (قوالب محدودة) | ص.٨ |
| استيراد/تصدير Themes مع سجل نسخ وRollback وإعادة ضبط | جزئي | `theme_store.py`، `theme_archive` tests | ص.٨ |
| Widgets: ساعة وطقس وتقويم ومهام وملاحظات | جزئي | `system_status.py`، `island_tasks.py` | ص.٨ |
| تخصيص الحركة وتقليلها وقارئ الشاشة والتركيز بلوحة المفاتيح | منفّذ | `a11y.py`، `tests/test_reduced_motion.py`، `tests/test_keyboard_access.py` | ص.٨ |
| توليد en_US.UTF-8 وar_EG.UTF-8 ولغتين مع Alt+Shift | منفّذ | `etc/default/locale`، `etc/locale.gen`، `localization.py` | ص.٨ |
| ترجمة واجهة المشروع ورسائله وإعداداته | جزئي | `localization.py`، `tests/test_arabic_coverage.py` | ص.٨ |
| RTL حقيقي للقوائم والنوافذ والحوارات والجداول | جزئي | `tests/test_arabic_localization.py` | ص.٨ |
| HiDPI 100/150/200% دون قص | جزئي | `tests/test_hidpi.py` | ص.٨ |
| تذكر لغة المستخدم بعد إعادة التشغيل | جزئي | `preferences.py` | ص.٨ |

## ٩. الرفيق الذكي — Abbshdy AI Mascot (ص.٩)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| أصول الشخصيات المرجعية (husky, white tiger, wolf, cat, …) | منفّذ | `mascot_assets.py`، `mascot_catalog.py`، `docs/MASCOT_DESIGN.md` | ص.٩ |
| حركات مستقلة: نوم، استيقاظ، طعام، فضول، اقتراب، اختباء، مطاردة | جزئي | `mascot_state.py`، `idle_pose.py`، `feeding_animation.py` | ص.٩ |
| عدم اعتراض المؤشر أو السيطرة على الشاشة | منفّذ | `pointer_safety` tests، `proximity.py` | ص.٩ |
| تفاعل الملفات بسحب وإفلات مع موافقة منفصلة | جزئي | `mascot_drop.py`، `island_drop.py` | ص.٩ |
| معاينة قبل القراءة وتأكيد قبل الحذف وسلة قابلة للاسترجاع | جزئي | `trash.py`، `file_manager_preview.py` | ص.٩ |
| حركات قراءة والتقاط وأكل مجازية دون التقاط محتوى | جزئي | `media_motion.py`، `cursor_play.py` | ص.٩ |
| إيقاف أثناء الألعاب ووضع Incognito دون التقاط محتوى | جزئي | `behavior_rules.py`، `preferences.py` | ص.٩ |
| مشغل فيديو بجانب Mascot ووضع Music بحركات راقصة | جزئي | `media_status.py`، `mascot_render.py` | ص.٩ |
| Developer Studio: محررات محلية وأدوات بناء واختبار | جزئي | `developer_studio.py`، `developer_tools.py` | ص.٩ |
| تمييز الأدوات المثبتة فعليًا عن المتاحة اختياريًا | جزئي | `package_inventory.py` | ص.٩ |
| IDE اختياري دون تشغيل كود غير موثوق تلقائيًا | جزئي | `developer_studio.py` | ص.٩ |

## ١٠. Abbshdy AI — المحرك والخصوصية (ص.١٠)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| مساعد محلي أولًا مع خدمات API بموافقة المستخدم | جزئي | `cloud_engine.py`، `engine_client.py`، `engine_chat.py` — المحرك على Cloudflare Workers AI بقرار المالك، والسؤال بيتبعت بموافقته وبحد مجاني واضح | ص.١٠ |
| إدارة نماذج قابلة للتبديل بحجم وquantization وRAM/VRAM | جزئي | `model_registry.py` (كتالوج محلي كبيانات)، `cloud_engine.MODELS` (موديلات الخدمة وأسعارها وتراخيصها) | ص.١٠ |
| الترقية إلى نماذج أكبر مستقبلًا دون إعادة بناء النظام | جزئي | `cloud_engine.py` — الموديل بيتغيّر بمعرّفه من غير تغيير كود | ص.١٠ |
| محادثة نصية وصوتية وفهم ملفات وصور وبحث | جزئي | `engine_chat.py` — نص بس؛ الصوت والملفات والصور والبحث لسه | ص.١٠ |
| ذاكرة محلية قابلة للتحكم ومسح السجل والذاكرة | منفّذ | `engine_memory.py` — مسح بند أو نوع أو الكل، والملف بيتفضّى | ص.١٠ |
| لوحة خصوصية: ما سيُرسل وإلى أي خدمة وحجمه | منفّذ | `privacy_panel.py` — تقسيم لكل خدمة بالحجم | ص.١٠ |
| حدود موارد وإيقاف النموذج عند الضغط أثناء الألعاب | منفّذ | `engine_budget.py` — حصة من الذاكرة واحتياطي، وصفر وقت اللعبة | ص.١٠ |
| قياس جودة على ١٠٠ مهمة عربية وإنجليزية | جزئي | `engine_benchmark.py` + `benchmark_tasks.py` — ١٠٠ مهمة بشروط قابلة للقياس، مفيش تشغيل حقيقي | ص.١٠ |
| إظهار النموذج الحقيقي ومصدره وترخيصه | منفّذ | `cloud_engine.MODELS` — المعرّف والترخيص والمصدر وسعر النيورون لكل موديل | ص.١٠ |

**حالة المحرك (٢٩ ديسمبر ٢٠٢٦):** المحرك كوده كامل ومختبَر بترانسبورت وهمي (٢٥٠+ اختبارًا في
وحداته)، و**مش بيسأل ولا بيرد فعليًا** لأن مفاتيح حساب Cloudflare (Account ID + API token) لسه
ماحصلتش. اللي فاضل حقيقي: المفاتيح، وأول تشغيل على الخدمة، وتوسيع المحادثة للصوت والملفات.
الحد المجاني ١٠٬٠٠٠ نيورون في اليوم بيتصفر ٠٠:٠٠ UTC، وأي دفع محتاج كلمة المالك.

## ١١. التطبيقات والأدوات والربط الخارجي (ص.١٠)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| متصفح افتراضي مع فحص الملفات قبل فتحها | جزئي | `reader.py`، `reader_window.py` | ص.١٠ |
| مركز برامج يوضح المصدر والتوقيع والإصدار والتبعيات | جزئي | `package_inventory.py`، `deb_inspect.py` | ص.١٠ |
| Office وPDF وMedia وCompression وPassword Manager وBackup | جزئي | `config/package-lists` | ص.١٠ |
| Python وDeveloper tools وSDKs وCompilers | جزئي | `config/package-lists` | ص.١٠ |
| واجهات APIs وPlugins مع إدارة مفاتيح آمنة | جزئي | `secret_store.py` (مفاتيح بالاسم، عرض مموّه، ملف ٠٦٠٠)، `plugin_registry.py` (صلاحيات معلنة وبوابة تشغيل؛ مفيش تنفيذ) | ص.١٠ |
| مزامنة اختيارية مع التخزين والنسخ الاحتياطي | جزئي | `trash.py`، `sync_plan.py` (خطة وموافقة، مفيش حذف، تعارض بيحتفظ بالاتنين)؛ مفيش ناقل لتخزين حقيقي | ص.١٠ |
| مراقبة CPU/GPU/RAM/Disk/Network/Temperature/Battery/Processes | منفّذ | `system_status.py` | ص.١٠ |
| إعدادات موحدة تميز بين إعدادات المستخدم والنظام والـVM | جزئي | `settings.py` | ص.١٠ |

## ١٢. تحديثات النظام وإدارة الإصدارات (ص.١١)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| قنوات Stable وBeta وExperimental منفصلة | منفّذ | `release_channels.py` — شروط كل قناة، وخطوة واحدة في المرة، ورفض بسبب واضح؛ ومابينشرش حاجة | ص.١١ |
| تحديثات موقعة ومتحققة من مصدرها بمانيفست وSHA256 | جزئي | `checkpoint_manifest.py` | ص.١١ |
| تحديث ذري مع Snapshot قبل التحديث وإمكانية Rollback | جزئي | `installer_profile_store.py` (ذرية الكتابة فقط) | ص.١١ |
| استعادة بعد انقطاع الكهرباء أو الشبكة أو امتلاء القرص | جزئي | `docs/RECOVERY_SNAPSHOTS.md` | ص.١١ |
| ملاحظات إصدار بالميزات والإصلاحات والمشاكل المعروفة | جزئي | `PROGRESS.md`، `HANDOVER.md` | ص.١١ |
| عدم تحويل ISO تجريبي إلى إصدار مستقر لمجرد الوصول لرقم Patch | حوكمة | `docs/QA_POLICY.md` | ص.١١ |

## ١٣–٢١. الحوكمة والمراحل والمعايير (ص.١١–١٦)

| البند | الحالة | الدليل من الكود | المصدر |
|---|---|---|---|
| نطاقات Patch 800 الثمانية بمعايير خروج | حوكمة | `docs/ROADMAP_800.md` | ص.١١ |
| تحسينات مستقبلية: إعداد أول ذكي وملفات أداء | جزئي | `first_boot.py` (أسئلة أول تشغيل بالترتيب، مابيخلصش قبل الإجابة، ومابيسألش عن كلمة سر)؛ ملفات الأداء لسه | ص.١٢ |
| تحسينات مستقبلية: SBOM وتوقيع الحزم | مش بدأ | لا يوجد كود | ص.١٢ |
| تحسينات مستقبلية: اختبارات وصول آلية ٨ ساعات | جزئي | `tests/test_accessible_names.py`، `test_a11y` | ص.١٢ |
| تحسينات مستقبلية: بوابة توافق للأجهزة | مش بدأ | لا يوجد كود | ص.١٢ |
| تحسينات مستقبلية: Crash reports محلية افتراضية | منفّذ | `crash_reports.py` — تنقية قبل الكتابة، ملف ٠٦٠٠، حد للعدد، والمشاركة مقفولة افتراضيًا | ص.١٢ |
| تحسينات مستقبلية: Plugin API وSDK موثقة | جزئي | `docs/PLUGIN_API.md` + `plugin_registry.py` + `plugin_sandbox.py` — العقد موثّق ومطبّق؛ الـSDK والـrunner لسه | ص.١٢ |
| تحسينات مستقبلية: متجر إضافات محلي وSandbox | جزئي | `plugin_registry.py` + `plugin_sandbox.py` — بوابة صلاحيات وجذور مسموحة؛ المتجر نفسه لسه | ص.١٢ |
| تحسينات مستقبلية: إدارة حسابات دون تخزين كلمات مرور | منفّذ | `accounts.py` — الخدمة والاسم وتاريخ دخول المالك؛ كلمة السر مرفوضة ومفيش مكان ليها | ص.١٢ |
| تحسينات مستقبلية: Game Mode وإدارة طاقة GPU | جزئي | `preferences.py`، `system_status.py` | ص.١٢ |
| تحسينات مستقبلية: شاشات متعددة وHDR وHiDPI | جزئي | `tests/test_hidpi.py` | ص.١٢ |
| تحسينات مستقبلية: Portable Live USB مع Persistent storage | مش بدأ | لا يوجد كود | ص.١٢ |
| معايير القبول الإحدى عشرة (مصدر، Artifacts، إقلاع، حِمل، استجابة، استقرار، توافق، ألعاب، عربية، أمان، استعادة) | حوكمة | `docs/QA_POLICY.md` | ص.١٣ |
| بروتوكول المقارنة مع Windows وKDE وMint وAndroid وSteam | حوكمة | — | ص.١٣ |
| المراحل التنفيذية A–H ببوابات قبول | حوكمة | `docs/ROADMAP_800.md` | ص.١٤ |
| قواعد العمل على GitHub (فرع مستقل لكل Patch، ثلاث بوابات، لا force push) | حوكمة | `AGENTS.md`، `docs/QA_POLICY.md` | ص.١٥ |
| قائمة تحقق قبل إعلان إصدار (١١ سؤالًا) | حوكمة | `docs/QA_POLICY.md` | ص.١٥ |
| سجل الحالة عند إعداد الوثيقة | حوكمة | `PROGRESS.md` | ص.١٦ |
| روابط مرجعية (repo، ROADMAP_800، AGENTS، PROGRESS، QA_POLICY، MASCOT_DESIGN، ARABIC_LOCALIZATION، GAME_COMPATIBILITY) | حوكمة | كلها موجودة في `docs/` | ص.١٦ |

## الجدول الزمني المحسوب

**المعدل ومصدره:**
- باتش كود + اختبارات: **١٣ دقيقة** (منتصف ١٠–١٥ المقاسين من عائلة التخزين في باتمان
  اليوم، حيث كان كل باتش يضيف اختباراته ويصلح فشلًا حتى صفر).
- دورة CI في هذا المستودع أطول: **~٤٥ دقيقة**، لأن `build-iso` يبني الصورة (~٣٥ دقيقة)
  ثم تُشغَّل اختبارات الإقلاع والفرمور (desktop، userspace، UEFI، BIOS) — قياس من
  التشغيل `52101175184` اليوم.
- قاعدة التحويل: باتش لكل بندين مفتوحين، ودورة CI لكل ٥ باتشات على الأكثر.
- الافتراض: **٤ ساعات عمل يوميًا، والجمعة إجازة.**

| المرحلة | البنود | الباتشات | عمل | CI | إجمالي | ينتهي |
|---|---|---|---|---|---|---|
| الرؤية والهوية الأساسية | ٥ | ٣ | ٠.٧ س | ١ (٠.٨ س) | ١.٤ س | ٢٧ ديسمبر ٢٠٢٦ |
| المثبّت والتثبيت والعتاد | ١٤ | ٧ | ١.٥ س | ٢ (١.٥ س) | ٣.٠ س | ٢٨ ديسمبر ٢٠٢٦ |
| الأمان والخصوصية | ٦ | ٣ | ٠.٧ س | ١ (٠.٨ س) | ١.٤ س | ٢٨ ديسمبر ٢٠٢٦ |
| Windows Bridge | ٩ | ٥ | ١.١ س | ١ (٠.٨ س) | ١.٨ س | ٢٨ ديسمبر ٢٠٢٦ |
| Universal Runtime | ١١ | ٦ | ١.٣ س | ٢ (١.٥ س) | ٢.٨ س | ٢٩ ديسمبر ٢٠٢٦ |
| سطح المكتب | ١٢ | ٦ | ١.٣ س | ٢ (١.٥ س) | ٢.٨ س | ٣٠ ديسمبر ٢٠٢٦ |
| الرفيق الذكي | ٩ | ٥ | ١.١ س | ١ (٠.٨ س) | ١.٨ س | ٣٠ ديسمبر ٢٠٢٦ |
| محرك Abbshdy AI | ٨ | ٤ | ٠.٩ س | ١ (٠.٨ س) | ١.٦ س | ٣١ ديسمبر ٢٠٢٦ |
| التطبيقات والتحديثات | ١٢ | ٦ | ١.٣ س | ٢ (١.٥ س) | ٢.٨ س | ٣١ ديسمبر ٢٠٢٦ |
| التحسينات المستقبلية | ١١ | ٦ | ١.٣ س | ٢ (١.٥ س) | ٢.٨ س | ٢ يناير ٢٠٢٧ |
| **الإجمالي** | **٩٧** | **٥١** | **١١.١ س** | **١٥ دورة (١١.٣ س)** | **٢٢.٣ س** | **٦ أيام عمل** |

## بنود مش داخلة الجدول — متوقفة على برّه

| البند | متوقف على |
|---|---|
| شهادة العتاد المرجعي (i7 جيل ١١، 16GB، RTX 3050) | **جهاز المالك الفعلي**؛ لا تُدّعى من CI |
| اختبار إقلاع BIOS/UEFI على جهاز حقيقي | **جهاز فعلي**؛ الموجود اليوم QEMU/OVMF فقط |
| تثبيت على قرص حقيقي وDual Boot | **قرص/جهاز المالك** + قراره |
| تأهيل أندرويد (Waydroid وأجهزة) | **جهاز أندرويد** |
| Windows Bridge بتشغيل Windows فعلي | **ترخيص Windows وISO** من المالك |
| قياس الألعاب (FPS، 1% low) | **حسابات الألعاب والأجهزة** |
| توقيع الحزم والإصدارات | **شهادة توقيع** — قرار شراء |
| معايير القبول الإحدى عشرة كبوابة إصدار | **قرار المالك** على تعريف «مقبول» |
