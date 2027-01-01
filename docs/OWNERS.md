# مالك كل سؤال

القاعدة اللي المالك قررها (١ يناير ٢٠٢٧، ١:٠٥ م): **سؤال واحد = مالك واحد**. موديولين
بيجاوبوا نفس السؤال بأرقام أو قواعد مختلفة = عيب، مش اختيار أسلوب. الموديول اللي بيجاوب
سؤال موديول تاني مالكه لازم يقرا الرد منه، مش يقرر تاني.

الملف ده سجل بيكبر: كل صف هنا اتأكد بقراءة الكود، مش بالاسم.

## الأسئلة اللي اتأكدت

| السؤال | المالك | اللي بيقرا منه |
|---|---|---|
| الماسك بيقف إمتى وليه وبيفضل يعمل إيه | `pause_rules.py` | `mascot_pause.py` (واجهة عربية)، `preferences.py` (الإعداد) |
| الماسك يقدر يلاحظ إيه من سطح المكتب | `observation_guard.py` | — (مفيش مالك تاني بيقرر) |
| الملف بيتاخد منه نسخة ولا لأ أثناء الحركات | `motion_without_capture.py` | — |
| لقطة الضيف بتفيت على القرص ولا لأ، والحجز والحد | `vm_snapshot_budget.py` | `vm_snapshot_space.py` (ترتيب المسح بس) |
| الإجراء ده محتاج أنهي هوية | `privilege_need.py` | — |
| وحدة systemd بتطلب صلاحية قد إيه | `unit_privilege_audit.py` | `security_center.py` |
| الإعداد ده للمالك ولا للجهاز ولا للـVM | `settings_scope.py` | `settings.py` |
| اللغة المختارة واتجاه الواجهة | `language_choice.py` | `localization.py`، `rtl_apply.py` |
| الشبكة NAT بس ومفيش باب داخل | `vm_network_policy.py` | — |
| الفيديو جانب الماسك: المكان والمقاس والحركة | `media_sidecar.py` | `media_motion.py` (الرسم) |
| التطبيق واخد أنهي صلاحيات وإيه اللي هيتشال | `app_data_reset.py` | `navlog.py` (السجل) |
| البرنامج مثبت ولا متاح ولا مش معروف | `program_status.py` | `package_inventory.py` |
| تنزيل بيتفتح ولا يتفحص ولا يترفض | `download_gate.py` | `download_flow.py`، `download_panel.py`، `download_actions.py` |
| سجل التنزيلات وبإيه بيتحفظ | `download_history.py` | — |
| الشاشات مترتبة إزاي وسطح المكتب قد إيه | `display_layout.py` | `bubble_placement.py`، `hidpi_fit.py` |
| الوصول بيتفحص إمتى وإزاي على ٨ ساعات | `a11y_sweep.py` | `a11y.py`، `tests/test_accessible_names.py` |
| عطل حصل: الحالة والمكان والسبب وخطة الإصلاح | `health_snapshot.py` ← `fault_detector.py` ← `fault_locator.py` ← `fault_cause.py` ← `repair_plan.py` | — |
| العملية اتقطعت فين وآمن إيه بعدها | `interrupt_recovery.py` | `restore_plan.py` |
| التحديث اتقبل ولا لأ | `self_update_verify.py` | `update_manifest.py`، `signature_check.py` |
| اللقطة صالحة ولا لأ | `snapshot_verify.py` | `checkpoint_pick.py` |

## صفوف اتفحصت وطلعت مكررة (مش هيتعملها موديول جديد)

| الصف في الخريطة | المالك الموجود |
|---|---|
| «تذكر لغة المستخدم بعد إعادة التشغيل» | `language_choice.py` |
| «NAT افتراضية فقط دون فتح وصول خارجي» | `vm_network_policy.py` |
| «مشغل فيديو بجانب Mascot ووضع Music» | `media_sidecar.py` + `media_motion.py` |
| «سجل تشغيل محلي يتيح إلغاء الصلاحيات وحذف بيانات التطبيق» | `app_data_reset.py` + `navlog.py` |

## إيه اللي الملف ده مابيثبتوش

إن كل سؤال في الخريطة ليه مالك — ده لسه شغل مراجعة صف صف. الملف بيسجّل اللي اتأكد
بالقراءة، واللي مش مسجّل معناه «لسه ماتراجعش»، مش «مالكش مالك».
