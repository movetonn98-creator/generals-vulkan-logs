# Анализ чёрного экрана Vulkan на LG Q92 5G

**Дата:** 2026-12-06  
**Режим:** READ-ONLY; единственное созданное изменение — этот отчёт. Исходный код, конфигурации, workflow, APK и игровые данные не изменялись.  
**Источники:** все части `decoded/` (217 файлов, 525 396 строк) и `decoded-vk/` (196 файлов, 461 740 строк), `black_screen_analysis_task.md`, `decoded/README.md`, `decoded-vk/README.md`, исходный проект `GeneralsZH-Q92`, файлы установленного мода `Generals Zero Hour (ENCHANCE)`.

**Важно о нумерации:** номера строк ниже относятся к конкретному `part-XXX.log`, а не к объединённому логу. Части идут в числовом порядке, как указано в `decoded/README.md:11` и `decoded-vk/README.md:11`.

---

## 1. Краткий вывод

**Причина чёрного экрана и перезапуска по имеющимся stderr-логам не доказана.** Доказан только Vulkan-специфичный дефект: **все попытки создания D3D8-шейдеров завершаются ошибкой `hr=0x8876086c` (`D3DERR_INVALIDCALL`)** — 10 попыток, 10 отказов, 5 уникальных файлов, 0 успехов.

При этом:

- оба запуска используют Enhanced-данные из папки `Generals Zero Hour (ENCHANCE)` — `decoded/part-001.log:1`, `decoded-vk/part-001.log:1`;
- GLES-запуск с этими же Enhanced-данными доходит до главного меню и рисует 3D shell-map — `decoded/part-185.log:804-807`, `decoded/part-187.log:2442-2445`;
- Vulkan-запуск тоже доходит до главного меню, рисует 3D shell-map и вызывает present — `decoded-vk/part-185.log:873-876`, `decoded-vk/part-187.log:989-990`, `decoded-vk/part-196.log:1778`;
- в stderr нет `SIGSEGV`, `SIGABRT`, tombstone, `VK_ERROR`, `device lost` или OOM; поиск по всем частям не нашёл таких записей;
- Vulkan-лог заканчивается штатным уходом в background на `t=25042ms` — `decoded-vk/part-196.log:2159-2161`;
- GLES-лог заканчивается background на `t=21296ms` — `decoded/part-217.log:286-289`;
- в каждом логе ровно один заголовок сборки и один старт движка (`decoded/part-001.log:9,26`; `decoded-vk/part-001.log:9,26`), то есть перезапуск внутри записанного интервала не зафиксирован.

**Вывод:**

> **Enhanced как данные мода не является доказанной причиной.**  
> **Отказ создания D3D8-шейдеров в Vulkan — доказанный дефект, но сам по себе не доказан как причина перезапуска.**  
> **Чёрный экран/рестарт происходят за пределами записанного stderr-интервала либо вообще не являются падением процесса.**

Отдельно необходимо учитывать, что GLES- и Vulkan-запуски — это **разные APK, разные CI-сборки и разные backend**. Это не чистый A/B-эксперимент «тот же бинарник, только renderer». Поэтому выводы ограничены уровнем «этап + механизм», а не «точная причина в конкретном коде».

---

## 2. Сведения об устройстве и графическом драйвере

### 2.1. Устройство

В самих stderr-логах модель телефона не печатается; идентифицируется GPU. Модель устройства указана в README проекта:

- LG Q92 5G (LM-Q920N), Android 12, Snapdragon 765G, Adreno 620 — `README.md:11-14`.

Логи подтверждают GPU:

- Vulkan: `Adreno (TM) 620` — `decoded-vk/part-175.log:1432`, `:1453`;
- GLES: `OpenGL ES 3.2 V@0502.0 ...` — `decoded/part-175.log:1416`.

### 2.2. GLES-запуск

| Параметр | Значение | Доказательство |
|---|---|---|
| Сборка | `SDL3 + DXVK Build`, CI `1795692922` | `decoded/part-001.log:8-9` |
| Backend | native GLES3, без Vulkan | `decoded/part-001.log:18` |
| D3D8 | `Direct3DCreate8_GLES` | `decoded/part-175.log:1398-1403` |
| GLES driver | `OpenGL ES 3.2 V@0502.0 (GIT@04b3b20189, I33dba811de, 1634749090)` | `decoded/part-175.log:1416` |
| S3TC | `s3tc=0` | `decoded/part-175.log:1418` |
| Package/lib | `com.generalsx.zerohour`, `libmain60.so` | `decoded/part-185.log:2630` |

### 2.3. Vulkan-запуск

| Параметр | Значение | Доказательство |
|---|---|---|
| Сборка | `SDL3 + DXVK Turnip-only Build`, CI `76` | `decoded-vk/part-001.log:8-9` |
| Backend | Vulkan forced, GLES/ANGLE disabled | `decoded-vk/part-001.log:16` |
| Turnip shim | `libvulkad.so`, сообщение о Turnip namespace shim | `decoded-vk/part-001.log:18-19` |
| DXVK | `DXVK: v1.9.2` | `decoded-vk/part-175.log:1403` |
| GPU | `Adreno (TM) 620` | `decoded-vk/part-175.log:1432`, `:1453` |
| Driver version | `512.502.0` | `decoded-vk/part-175.log:1433`, `:1454` |
| Vulkan version | `1.1.128` | `decoded-vk/part-175.log:1434` |
| Memory heap | 5508 MiB + 256 MiB | `decoded-vk/part-175.log:1435-1446` |
| Queues | Graphics: 0, Transfer: 0 | `decoded-vk/part-175.log:1526-1528` |
| Package/lib | `com.generalsx.zerohour.enchance`, `libmain.so` | `decoded-vk/part-185.log:2699` |

### 2.4. Критичное расхождение с заявленным драйвером

README проекта заявляет Mesa Turnip `v25.3.0-rc.11` — `README.md:16`, а исходный проект собирает DXVK `v2.6` — `cmake/dx8.cmake:19`.

Однако в логе:

- `DXVK: v1.9.2` — `decoded-vk/part-175.log:1403`;
- `Driver: 512.502.0`, `Vulkan: 1.1.128` — `decoded-vk/part-175.log:1433-1434`.

Это свойства, характерные для активного Qualcomm-драйвера, а не для Mesa Turnip 25.3. Сообщение о Turnip namespace shim (`decoded-vk/part-001.log:18-19`) не доказывает, что Turnip стал активным ICD: фактические device properties говорят об обратном. Причина расхождения не установлена — возможен откат на системный ICD, ошибка выбора драйвера или особенность конкретной сборки. Для доказательства нужны `driverName`, `driverInfo`, `VK_ICD_FILENAMES` и список загруженных `.so`.

### 2.5. Разные APK — важный confound

GLES-лог относится к пакету `com.generalsx.zerohour` и библиотеке `libmain60.so` — `decoded/part-185.log:2630`.  
Vulkan-лог относится к пакету `com.generalsx.zerohour.enchance` и библиотеке `libmain.so` — `decoded-vk/part-185.log:2699`.

Текущий исходный проект собирает `applicationId 'com.generalsx.zerohour'` — `android/app/build.gradle:30`. Пакет `.enchance` в анализируемом дереве отсутствует. Это значит:

1. сравниваются не только backend, но и разные APK/сборки;
2. код `.enchance`-варианта нельзя проверить по текущему исходнику;
3. GLES-лог не является чистым контролем для Vulkan-лога;
4. вывод «виноват Enhanced» был бы подменой корреляции.

---

## 3. Сравнение GLES и Vulkan по этапам запуска

### 3.1. Общая последовательность

Оба лога начинаются с одной и той же рабочей папки и одной и той же базовой папки:

- `decoded/part-001.log:1-2`;
- `decoded-vk/part-001.log:1-2`.

Оба используют один и тот же build marker:

- `GX-BUILD-MARKER 20260801-multipass-terrain-fix m_multiPassTerrain=1` — `decoded/part-001.log:12`, `decoded-vk/part-001.log:12`.

Но сборки разные:

- GLES: CI `1795692922`, native GLES;
- Vulkan: CI `76`, Turnip-only, DXVK v1.9.2.

### 3.2. Поэтапная таблица

| № | Этап | GLES | Vulkan | Оценка |
|---|---|---|---|---|
| 1 | Android Activity, загрузка нативных библиотек | В stderr Activity/JNI/linker не логируются; старт начинается с рабочей папки — `decoded/part-001.log:1`, затем `SDL3GameEngine::init()` — `:26` | То же — `decoded-vk/part-001.log:1`, `:26`; package/lib видны позже — `decoded-vk/part-185.log:2699` | Явных linker/JNI-ошибок нет; но Android-часть в stderr не покрыта |
| 2 | SDL3 и создание окна | `Initializing SDL3 video subsystem` — `decoded/part-001.log:15`; GLES window — `:19-23` | `Initializing SDL3 video subsystem` — `decoded-vk/part-001.log:15`; Vulkan window — `:20-23` | Окно создаётся в обоих |
| 3 | Выбор backend | `Using native GLES3 backend (no Vulkan)` — `decoded/part-001.log:18` | `Turnip-only profile: Vulkan forced; GLES/ANGLE disabled` — `decoded-vk/part-001.log:16` | Ожидаемое различие, не ошибка |
| 4 | Инициализация графического устройства | `Direct3DCreate8_GLES` → `WW3D::Init() returned: 0` — `decoded/part-175.log:1398-1403` | `libdxvk_d3d8.so` → `D3D8` возвращён, `WW3D::Init() returned: 0` — `decoded-vk/part-175.log:1398-1403`, `:1447-1448` | Оба устройства созданы |
| 5 | Vulkan instance / physical device | Не применимо (GLES) | Instance отдельной строкой не логируется; DXVK сразу печатает device properties — `decoded-vk/part-175.log:1432-1434` | Успех instance не доказан прямой строкой, но device properties и дальнейшая работа говорят, что instance/physical device созданы |
| 6 | Выбор GPU и характеристики | GLES driver — `decoded/part-175.log:1416` | Adreno 620, driver 512.502.0, Vulkan 1.1.128, heaps — `decoded-vk/part-175.log:1432-1446` | GPU выбран; активен Qualcomm-драйвер |
| 7 | Extensions и features | Не применимо | Включённые instance extensions — `decoded-vk/part-175.log:1426-1429`; device extensions — `:1455-1465`; features — `:1466-1525` | Список включённых extension не содержит timeline semaphore, synchronization2, dynamic rendering, maintenance4; это не доказывает их отсутствие в драйвере, но показывает, что DXVK их не включил |
| 8 | Logical device и очереди | Не применимо | `Graphics : 0`, `Transfer : 0` — `decoded-vk/part-175.log:1526-1528` | Logical device и очереди созданы |
| 9 | Android surface и swapchain | Окно 2298×1038, internal 1280×576 — `decoded/part-175.log:1407-1409`; позже resize 2400×1080 — `decoded/part-185.log:2633` | `ResetSwapChain` с 2298×1038 — `decoded-vk/part-175.log:1535-1543`; `SDL_SetWindowSize` error — `decoded-vk/part-185.log:2710`; фактический swapchain 2400×1080, `VK_FORMAT_R8G8B8A8_UNORM`, `VK_PRESENT_MODE_MAILBOX_KHR`, 3 images — `:2817-2828` | Surface создаётся; swapchain создаётся даже после WSI-ошибки; ошибок acquire/present в логе нет |
| 10 | Render pass, framebuffer, pipeline | Не применимо | DXVK internal не логируется; после отказов шейдеров 3D-сцена всё равно рисуется — `decoded-vk/part-187.log:989-990` | Нет доказанной ошибки pipeline; часть pipeline работает |
| 11 | Загрузка и компиляция шейдеров | **0 попыток**: gate `getChipset() < DC_GENERIC_PIXEL_SHADER_1_1` возвращает `E_FAIL` до загрузки — `W3DShaderManager.cpp:3126-3127`; в логах нет `[ASSET_LOAD]` | **10 попыток / 10 отказов / 0 успехов**: `terrain.pso`, `roadnoise2.pso`, `fterrain.pso`, `monochrome.pso`, `Trees.vso` — `decoded-vk/part-175.log:1545-1566`, `decoded-vk/part-185.log:2711-2740` | Первый конкретный дефект Vulkan |
| 12 | Текстуры, буферы, ресурсы | `texchurn` создаёт текстуры, включая 1920×1080 и 512×512 — `decoded/part-185.log:2630-2635` | `texchurn` создаёт 1920×1080, 512×512, 2400×1080 — `decoded-vk/part-185.log:2699`, `:2736`, `:2743` | Оба создают ресурсы; явных ошибок текстур нет |
| 13 | Первый кадр | `GX-PERF-SCENE frames=1 ... total=0.01` — `decoded/part-185.log:2638`; затем 3D terrain — `decoded/part-187.log:2444` | `GX-PERF-SCENE frames=1 ... total=0.02` — `decoded-vk/part-185.log:2745`; затем 3D terrain — `decoded-vk/part-187.log:990` | Оба доходят до кадра |
| 14 | Present и вывод | `present=0.47ms` — `decoded/part-196.log:486`; ~60 fps — `:2657` | `present=1.00ms` — `decoded-vk/part-196.log:1778`; ~30 fps — `:1318` | Present-путь вызывается; видимость изображения по stderr не проверяется |
| 15 | Ошибки, завершение, перезапуск | Background `t=21296ms` — `decoded/part-217.log:286-289`; последняя строка — 2D-рендер `:661` | Background `t=25042ms` — `decoded-vk/part-196.log:2159-2161`; последняя строка — 2D-рендер `:2243` | В stderr нет падения/перезапуска; лог заканчивается background |

### 3.3. Enhanced-данные: что именно загружается

В логах нет строки `Enhanced mode` или отдельного графического флага. Доказано только использование Enhanced-папки и ZHE-архивов.

| Компонент | Используется? | Доказательство |
|---|---|---|
| `!ZHE8INI_99.big` — модовые INI | Да | `decoded/part-001.log:45`, `decoded-vk/part-001.log:45`; «mod is installed» — `decoded/part-001.log:524`, `decoded-vk/part-001.log:523` |
| `!ZHE8Language_99.big` — строки | Да | 7681 label — `decoded/part-001.log:894-897`, `decoded-vk/part-001.log:893-896` |
| `!ZHE8TexturesBaseHD_*`, `!ZHE8TexturesCivilianHD_*`, `!ZHE9Textures_*` | Да | `decoded/part-001.log:53-100`, `decoded-vk/part-001.log:53-100` |
| `!ZHE8W3D_*`, `!ZHE8Terrain_99.big` | Да | те же списки `[gxbig] loaded` |
| `!ZHE8UIFHD_99.big` | Да | есть в списке; `!ZHE8UIHD_99.big.off` и `!ZHE8UIQHD_99.big.off` отключены расширением `.off` |
| `ShadersZH.big` | Да | `decoded/part-001.log:111`, `decoded-vk/part-001.log:111` |
| `ReShade.ini`, `DefaultPreset.ini`, `reshade-shaders`, корневые `d3d8.dll`/`d3d9.dll` | Файлы есть, но в этих запусках не загружаются | Vulkan грузит `libdxvk_d3d8.so` — `decoded-vk/part-175.log:1398`; GLES использует native GLES — `decoded/part-175.log:1398`; строк ReShade в логах нет |
| `zhepatch.ini` | Файл есть; в логах не читается | `zhepatch.ini:2` — `Edition=Standard Edition`, `:3` — `Version=1.0.0a` |

Дополнительно:

- `DefaultOptions.ini` мода предлагает `StaticGameLOD = High`, `TextureReduction = 0`, `UseShadowVolumes = yes` — `DefaultOptions.ini:8-19`;
- фактический пользовательский `Options.ini` содержит `StaticGameLOD = Medium`, `TextureReduction = 1`, `UseShadowVolumes = no`, `ShowTrees = no` — `Options.ini:39,42,49,38`;
- оба лога читают один и тот же `Options.ini` с 50 ключами — `decoded/part-001.log:152-153`, `decoded-vk/part-001.log:151-152`.

**Следствие:** логи доказывают Enhanced-данные, но не доказывают отдельный «режим Enhanced» и не обязательно отражают High/Ultra-пресет. Если пользователь включает Enhanced-режим, который меняет `Options.ini` на High, эти логи могут быть не про тот конфиг.

---

## 4. Первое существенное расхождение

### 4.1. Ожидаемое различие

Первое различие — выбор backend:

- GLES: `decoded/part-001.log:18`;
- Vulkan: `decoded-vk/part-001.log:16`.

Это различие by design и не является ошибкой.

### 4.2. Первое поведенческое расхождение

Первое существенное расхождение — capabilities/filters:

- GLES: `chipset=0`, `renderToTexture=0`, `bw/motionBlur/crossFade=0x0` — `decoded/part-175.log:1426`;
- Vulkan: `chipset=12`, `renderToTexture=1`, все три фильтра ненулевые — `decoded-vk/part-175.log:1571`.

Это не Enhanced-различие. `W3DShaderManager::getChipset()` классифицирует устройство по `maxTextures` и версии pixel shader — `W3DShaderManager.cpp:3097-3113`. GLES сообщает PS 0 → `chipset=0`; Vulkan/D8VK сообщает ≥1.1 → `chipset=12`. Поэтому GLES вообще не грузит шейдеры, а Vulkan пытается.

### 4.3. Первая конкретная ошибка

```
[ASSET_LOAD] Attempting to load shader (PIXEL): file='shaders\terrain.pso'
[ASSET_LOAD] File found: path='shaders/terrain.pso' size=60 bytes
[ASSET_FAIL] Failed to create PIXEL shader: original='shaders\terrain.pso' hr=0x8876086c
```

`decoded-vk/part-175.log:1545-1548`

То же для:

- `shaders\roadnoise2.pso`, 80 байт — `decoded-vk/part-175.log:1551-1554`;
- `shaders\fterrain.pso`, 56 байт — `:1557-1560`;
- `shaders\monochrome.pso`, 68 байт — `:1563-1566`;
- `shaders\Trees.vso`, 168 байт — `decoded-vk/part-185.log:2737-2740`.

Файлы **найдены** (`File found`), ошибка возникает на `CreatePixelShader` / `CreateVertexShader` — `W3DShaderManager.cpp:3191-3208`, а не на VFS.

Первый отказ находится между:

- `WINDOW_RESIZED t=4809ms` — `decoded-vk/part-175.log:1532`;
- `WINDOW_RESIZED t=5618ms` — `:1569`.

То есть примерно **4.8–5.6 с** после старта.

### 4.4. Связано ли это с чёрным экраном?

**Прямая связь не доказана.** Причина:

- после отказов Vulkan входит в main loop — `decoded-vk/part-185.log:2695`;
- рисует 3D shell-map — `decoded-vk/part-187.log:989-990`;
- вызывает present — `decoded-vk/part-196.log:1778`;
- уходит в background только на 25.042 с — `decoded-vk/part-196.log:2159-2161`.

Исходник также показывает fallback:

- `TerrainShaderPixelShader::init()` при ошибке `terrain.pso` ставит `pixelShadersAvailable = FALSE` и логирует «using 2-stage fallback» — `W3DShaderManager.cpp:1996-2001`;
- `FlatTerrainShaderPixelShader::init()` при ошибке возвращает `FALSE` — `W3DShaderManager.cpp:3686-3688`.

**Вывод:** отказ шейдеров — первый подтверждённый дефект Vulkan, но не доказанная причина перезапуска. Он может объяснять отсутствие части эффектов или чёрную 3D-сцену, но не полный чёрный экран вместе с UI и не завершение процесса.

### 4.5. WSI-ошибка — позже и не fatal

`err: SDL3 WSI: SDL_SetWindowSize: That operation is not supported` — `decoded-vk/part-185.log:2710`.

Сразу после неё:

- `ResetSwapChain` завершается;
- фактический swapchain: `VK_FORMAT_R8G8B8A8_UNORM`, `VK_PRESENT_MODE_MAILBOX_KHR`, `2400x1080`, 3 images — `decoded-vk/part-185.log:2817-2828`.

Это подтверждает, что WSI-ошибка не остановила создание swapchain. Она может быть причиной визуального дефекта, но доказательства нет.

### 4.6. Формальный ответ по пункту 4 задания

| Вопрос | Ответ |
|---|---|
| Последний этап, который Vulkan проходит успешно | logical device/queues — `decoded-vk/part-175.log:1526-1528`; создание initial swapchain — `:1535-1543`; далее main loop, 3D и present также работают — `decoded-vk/part-187.log:989-990`, `decoded-vk/part-196.log:1778` |
| Первый этап, который проходит неправильно | создание D3D8-шейдеров: 10 отказов из 10 — `decoded-vk/part-175.log:1545-1566`, `decoded-vk/part-185.log:2711-2740` |
| Событие непосредственно перед появлением чёрного экрана | **не установлено**: в stderr нет времени появления чёрного экрана, нет screenshot/SurfaceFlinger/logcat; последняя запись — background на `t=25042ms` — `decoded-vk/part-196.log:2159-2161` |
| Доказанная связь между этим событием и завершением приложения | **нет**: после шейдерных отказов процесс продолжает 3D и present; tombstone/`SIGSEGV`/`VK_ERROR` отсутствуют |

---

## 5. Подробный разбор ошибок Vulkan

### 5.1. Отказ создания D3D8-шейдеров

| Параметр | Значение |
|---|---|
| Всего попыток | 10 |
| Pixel shader fail | 8 |
| Vertex shader fail | 2 |
| Успешно | 0 |
| Уникальных файлов | 5 |
| HRESULT | `0x8876086c` (`D3DERR_INVALIDCALL`) |

Первая серия — `decoded-vk/part-175.log:1545-1566`:

- `terrain.pso` — 60 байт;
- `roadnoise2.pso` — 80 байт;
- `fterrain.pso` — 56 байт;
- `monochrome.pso` — 68 байт.

Вторая серия после `ResetSwapChain` — `decoded-vk/part-185.log:2711-2740`:

- те же четыре;
- плюс `Trees.vso` — 168 байт.

Это важно: падают **и базовые шейдеры** из `shaders.big` (`terrain.pso`, `roadnoise2.pso`, `monochrome.pso`), и ZH-шные (`fterrain.pso`, `Trees.vso` из `ShadersZH.big`). Следовательно, это не «битый шейдер конкретного Enhanced-мода».

В логе нет внутренней причины D8VK/DXVK — только HRESULT от engine. `DXVK_LOG_LEVEL=info` установлен в `decoded-vk/part-001.log:3`, но конкретная ошибка компиляции/создания shader module не напечатана. Нельзя утверждать, что именно драйвер отклонил SPIR-V, или что ошибка произошла в D8VK-обёртке.

### 5.2. Surface/swapchain

| Событие | Строка | Оценка |
|---|---|---|
| `ResetSwapChain` с 2298×1038 | `decoded-vk/part-175.log:1535-1543` | Успешно |
| `err: SDL3 WSI: SDL_SetWindowSize...` | `decoded-vk/part-185.log:2710` | Подтверждено; WSI resize |
| `VK_FORMAT_R8G8B8A8_UNORM` | `decoded-vk/part-185.log:2818` | Формат выбран |
| `VK_PRESENT_MODE_MAILBOX_KHR` | `decoded-vk/part-185.log:2819` | Present mode выбран |
| `2400x1080`, 3 images | `decoded-vk/part-185.log:2820-2821` | Swapchain создан |
| color space | В stderr не печатается | **Недостающие данные**; color space нельзя проверить по логу |
| `VK_ERROR`, `device lost`, acquire/present errors | — | Не найдено |

Surface creation отдельной строкой не логируется, но successful swapchain и последующий present говорят, что surface/swapchain в целом работают. `SDL_SetWindowSize` — единственная `err:`-строка, и она не предотвратила создание swapchain.

**Ограничение:** по логу нельзя доказать, что swapchain images действительно были получены и показаны: DXVK не печатает результат каждого `vkAcquireNextImageKHR`/`vkQueuePresentKHR`, а `present=1.00ms` — это таймер engine, не подтверждение видимого кадра. Ошибки acquire/present в stderr отсутствуют, но это не то же самое, что успешная визуализация.

### 5.3. Extensions и features

**Важно:** в stderr нет полного результата `vkEnumerateDeviceExtensionProperties`/`vkEnumerateInstanceExtensionProperties`. Поэтому приведённый ниже список — это **включённые** extensions, а не все **доступные** на Adreno 620. Какие extensions действительно доступны, по этим логам установить нельзя; это недостающие данные.

Включённые instance extensions — `decoded-vk/part-175.log:1426-1429`:

- `VK_KHR_android_surface`;
- `VK_KHR_get_surface_capabilities2`;
- `VK_KHR_surface`.

Включённые device extensions — `decoded-vk/part-175.log:1455-1465`:

- `VK_EXT_host_query_reset`;
- `VK_EXT_vertex_attribute_divisor`;
- `VK_KHR_create_renderpass2`;
- `VK_KHR_depth_stencil_resolve`;
- `VK_KHR_draw_indirect_count`;
- `VK_KHR_driver_properties`;
- `VK_KHR_image_format_list`;
- `VK_KHR_sampler_mirror_clamp_to_edge`;
- `VK_KHR_shader_float_controls`;
- `VK_KHR_swapchain`.

В этом списке нет `VK_KHR_timeline_semaphore`, `VK_KHR_synchronization2`, `VK_KHR_dynamic_rendering`, `VK_KHR_maintenance4`. Это **не доказывает**, что драйвер их не поддерживает; это значит, что DXVK их не включил. Ошибок синхронизации в логе нет.

Features — `decoded-vk/part-175.log:1466-1525`:

- `textureCompressionBC: 0` — `:1484`;
- `dualSrcBlend: 0` — `:1474`;
- `logicOp: 0` — `:1475`;
- `tessellationShader: 0` — `:1472`;
- `geometryShader: 1`;
- `samplerAnisotropy: 1`;
- `nullDescriptor: 0` — `:1515`.

Нет доказательства, что DXVK или engine запросили неподдерживаемую функцию. Отсутствие `textureCompressionBC` — потенциальная проблема для Enhanced HD-текстур, но в записанном окне текстурных ошибок нет.

### 5.4. Синхронизация и память

- Очереди: `Graphics : 0`, `Transfer : 0` — `decoded-vk/part-175.log:1526-1528`.
- Semaphore/fence: отдельных строк создания/ожидания в stderr нет; DXVK internal не логируется.
- Command buffers: отдельных ошибок allocate/begin/end/submit нет; DXVK не печатает каждый командный буфер.
- `VK_ERROR`, `device lost`, `vkQueueSubmit`/`vkQueuePresent` errors — не найдены.
- Память на этапе инициализации: VK `355248 kB` — `decoded-vk/part-183.log:1670`; GLES `329748 kB` — `decoded/part-183.log:1601`.
- OOM/`VK_ERROR_OUT_OF_*` — не найдено.

Отсутствие явных ошибок синхронизации не доказывает, что их нет: драйвер может вернуть ошибку без текста, а процесс — упасть после конца stderr. Но в имеющихся данных нет основания утверждать synchronization bug.

### 5.5. Android/нативные ошибки

| Проверка | Результат |
|---|---|
| `SIGSEGV`, `SIGABRT`, `SIGBUS` | Не найдено |
| tombstone / debuggerd | Не найдено |
| linker errors | Не найдено |
| JNI errors | В stderr не видны |
| Второй старт движка | Не найдено: один `CI build number` и один `SDL3GameEngine::init() starting` в каждом логе — `decoded/part-001.log:9,26`, `decoded-vk/part-001.log:9,26` |
| Финальное состояние | Background: GLES `decoded/part-217.log:286-289`; VK `decoded-vk/part-196.log:2159-2161` |

Это не доказывает, что процесс не был убит Android после конца stderr. Это доказывает только, что в stderr нет записанного падения.

### 5.6. Вторичные предупреждения

| Предупреждение | Строка | Оценка |
|---|---|---|
| `D3D9: VK_FORMAT_A4R4G4B4_UNORM_PACK16_EXT -> ...` | `decoded-vk/part-175.log:1431` | Форматный fallback; не crash |
| `DXVK: No state cache file found` | `decoded-vk/part-175.log:1529-1530` | Ожидаемо при первом запуске |
| `D3D9DeviceEx::SetupFPU: not supported on this arch.` | `decoded-vk/part-175.log:1534` | Вторично |
| `WARNING: DX8WebBrowser::Initialize() - Linux stub` | `decoded-vk/part-175.log:1608` | Не связано с рендером |
| `Unhandled render state 136` | `decoded-vk/part-185.log:2816` | Один state; не crash |

---

## 6. Таблица гипотез и достоверности

| # | Гипотеза | Статус | Доказательства | Что нужно для проверки |
|---|---|---|---|---|
| H1 | Enhanced-данные сами по себе вызывают black/restart | **Не подтверждается логами** | Оба лога Enhanced; GLES Enhanced доходит до меню и 3D — `decoded/part-185.log:804-807`, `decoded/part-187.log:2444`; VK тоже доходит — `decoded-vk/part-187.log:990` | Vulkan-запуск без Enhanced (vanilla control) |
| H2 | ReShade Enhanced несовместим с DXVK/Vulkan | **Исключена имеющимися данными** для этих запусков | ReShade-строк нет; VK грузит `libdxvk_d3d8.so` — `decoded-vk/part-175.log:1398`; GLES native — `decoded/part-175.log:1398` | Проверить, не загружает ли `.enchance` APK ReShade иначе |
| H3 | Модовые шейдеры `fterrain.pso`/`Trees.vso` — причина | **Не подтверждается логами** как единственная причина | Базовые `terrain.pso`, `roadnoise2.pso`, `monochrome.pso` падают так же — `decoded-vk/part-175.log:1548-1566` | Сравнить с vanilla Vulkan |
| H4 | HD-текстуры / BC-компрессия ломают Vulkan | **Вероятна, но не доказана** | `textureCompressionBC: 0` — `decoded-vk/part-175.log:1484`; Enhanced-текстуры DXT; но ошибок текстур нет, 3D идёт; GLES тоже без s3tc — `decoded/part-175.log:1418`, software fallback — `decoded/part-187.log:2443` | DXVK debug + загрузка конкретной карты; тест без HD-архивов |
| H5 | D8VK/DXVK v1.9.2 не создаёт D3D8-шейдеры на Adreno 620 | **Подтверждена логами** как дефект | 10/10 отказов, 0 успехов — `decoded-vk/part-175.log:1545-1566`, `decoded-vk/part-185.log:2711-2740` | Внутренний DXVK debug; тест другой версии |
| H6 | Отказ шейдеров вызывает перезапуск | **Не подтверждается логами** | После отказов engine продолжает 3D и present — `decoded-vk/part-187.log:989-990`, `decoded-vk/part-196.log:1778` | Tombstone/logcat |
| H7 | Активен не Turnip, а Qualcomm-драйвер | **Подтверждена** как расхождение; **не доказана** как причина | `512.502.0`/`1.1.128` — `decoded-vk/part-175.log:1433-1434`; README Turnip 25.3 — `README.md:16` | `driverName`, `driverInfo`, ICD path |
| H8 | WSI/resize `SDL_SetWindowSize` вызывает чёрный экран | **Событие подтверждено; причинность не доказана** | `err:` — `decoded-vk/part-185.log:2710`; swapchain 2400×1080 создан — `:2817-2828` | Screenshot/SurfaceFlinger; тест без resize |
| H9 | Ошибка синхронизации semaphore/fence | **Не подтверждается логами** | Нет `VK_ERROR`, device lost, timeline/sync2 в enabled list; но и нет доказательства отсутствия | DXVK debug + validation layers |
| H10 | OOM из-за Enhanced HD-текстур | **Исключена** для записанного окна | VK 355 MB, GLES 330 MB — `decoded-vk/part-183.log:1670`, `decoded/part-183.log:1601`; OOM нет | Логи памяти при загрузке карты |
| H11 | Процесс падает/перезапускается | **Не подтверждается логами**; окончательно не исключена | Нет tombstone/SIGSEGV; лог заканчивается background; один init на лог — `decoded-vk/part-196.log:2159-2161`, `decoded-vk/part-001.log:26` | logcat crash buffer + tombstone |
| H12 | «Enhanced mode» — отдельный флаг, которого нет в логах | **Не подтверждается логами** | `zhepatch.ini:2` — только `Edition=Standard Edition`; явного флага нет; Options Medium/Low — `Options.ini:39,42,49` | Уточнить, что именно включает пользователь, и сохранить конфиг лаунчера |

---

## 7. Наиболее вероятная первопричина

### 7.1. Доказанный уровень

Наиболее вероятная **подтверждённая** причина дефекта Vulkan-рендера:

> **D8VK/DXVK v1.9.2 на активном Qualcomm Adreno 620 driver 512.502.0 / Vulkan 1.1.128 не создаёт ни один D3D8-шейдер: 10 из 10 попыток возвращают `D3DERR_INVALIDCALL`.**

Это не Enhanced-ассет и не конкретный мод-шейдер: падают и базовые `shaders.big`, и `ShadersZH.big`. Это также не «Vulkan вообще не работает»: device, queue, swapchain, 3D shell-map и present работают.

### 7.2. Причина чёрного экрана — не доказана

Если экран полностью чёрный, включая UI, отказ 3D-шейдеров — недостаточное объяснение: 2D-текст и меню рисуются отдельно, и в логе есть 2D-рендер после меню (`decoded-vk/part-196.log:2243`). Тогда вероятнее:

1. **Presentation/WSI/device-lost**, не попавший в stderr;
2. **Сбой при загрузке Enhanced-карты/HD-текстур**, которого нет в логе;
3. **Full-frame filter/overlay** (Vulkan включает RTT-фильтры, GLES — нет: `decoded-vk/part-175.log:1571` vs `decoded/part-175.log:1426`);
4. **Баг конкретного `.enchance` APK**, исходников которого нет в дереве.

Все четыре — гипотезы, ни одна не доказана.

### 7.3. Причина перезапуска — не доказана

Возможны два варианта:

- процесс действительно падает после конца stderr (нужен tombstone/logcat);
- пользователь вручную перезапускает игру после чёрного экрана.

В логе нет второго старта: ровно один `CI build number` и один `SDL3GameEngine::init() starting` — `decoded-vk/part-001.log:9,26`.

### 7.4. Итоговая формулировка

> **Наиболее вероятная первопричина в рамках доказанного — не Enhanced, а Vulkan/D8VK-путь: старый D8VK/DXVK v1.9.2 на активном Qualcomm-драйвере, с полным отказом создания D3D8-шейдеров.**  
> **Причина именно чёрного экрана и перезапуска по stderr не установлена; для неё нужен crash/visual-лог.**

---

## 8. Какие данные ещё нужны

1. **Полный logcat того же запуска**, не только stderr:
   - `adb logcat -b all -v threadtime`;
   - `adb logcat -b crash`;
   - `adb shell dumpsys dropbox --print`;
   - `/data/tombstones` или debuggerd backtrace.
2. **Точный характер «чёрного экрана»**:
   - чёрный сразу после запуска или после главного меню;
   - виден ли UI/курсор/звук;
   - приложение само перезапускается или пользователь перезапускает;
   - screenshot/screenrecord.
3. **Один и тот же APK для GLES и Vulkan** или GLES-запуск `.enchance`-пакета. Сейчас:
   - GLES: `com.generalsx.zerohour` / `libmain60.so` — `decoded/part-185.log:2630`;
   - Vulkan: `com.generalsx.zerohour.enchance` / `libmain.so` — `decoded-vk/part-185.log:2699`.
4. **Vulkan без Enhanced** (чистая vanilla-папка) как контроль.
5. **Фактический ICD**: `driverName`, `driverInfo`, `VK_ICD_FILENAMES`, список загруженных `.so`; почему Turnip-shim выдал Qualcomm-драйвер.
6. **Внутренняя ошибка D8VK/DXVK** на `CreatePixelShader`: нужен debug-лог или instrumented-сборка, потому что сейчас есть только HRESULT.
7. **`Options.ini` и конфиг лаунчера на момент сбоя**: текущий файл Medium/Low — `Options.ini:39,42,49`; если Enhanced-режим включает High, это другой конфиг.
8. **Исходники/APK `.enchance`-сборки**: в текущем репозитории её нет; `applicationId` — `com.generalsx.zerohour` — `android/app/build.gradle:30`.

---

## 9. Конкретный план исправления

**Сейчас ничего не менять:** это план проверки/исправления после сбора доказательств. Не менять версию DXVK «наугад» и не пересобирать APK без контрольного эксперимента.

### Этап 1. Зафиксировать реальный сбой

1. Собрать logcat/tombstone (раздел 8).
2. Определить, падает ли процесс или только чёрный кадр.
3. Зафиксировать, на каком действии: запуск, главное меню, загрузка карты, старт матча.

### Этап 2. Устранить confound сборок

1. Проверить `android/app/build.gradle:30` и наличие `.enchance`-варианта.
2. Использовать один package/APK для GLES и Vulkan или один runtime-переключатель backend.
3. В `Core/Libraries/Source/WWVegas/WW3D2/dx8wrapper.cpp:797-828` проверить выбор backend и загрузку `libdxvk_d3d8.so`; добавить логирование фактического ICD/driverName.
4. Сравнить с vanilla-данными без `!ZHE*`.

### Этап 3. Проверить шейдерный путь

1. В `Core/GameEngineDevice/Source/W3DDevice/GameClient/W3DShaderManager.cpp:3124-3208` (`LoadAndCreateD3DShader`) проверить:
   - корректность `DWORD`-чтения shader-файла;
   - версию shader-байткода;
   - передачу `pDeclaration`/`Usage`;
   - возврат `HRESULT` из D8VK.
2. В `W3DShaderManager.cpp:1968-2010` (`TerrainShaderPixelShader::init`) и `W3DShaderManager.cpp:3686-3688` (`FlatTerrainShaderPixelShader::init`) проверить fallback: он должен оставаться рабочим.
3. В `W3DShaderManager.cpp:3191-3208` добавить/включить логирование внутренней ошибки D8VK, а не только `hr`.
4. Сравнить с DXVK v2.6 (`cmake/dx8.cmake:19`) только в контролируемом эксперименте, не как «слепой апгрейд».

### Этап 4. Проверить presentation/filters

1. В `W3DShaderManager.cpp:702-724` (`ScreenCrossFadeFilter::init`) и `W3DShaderManager.cpp:2768-2777` (лог `GX-FILTER`) проверить, активируется ли full-frame crossfade при старте.
2. В `Core/GameEngineDevice/Source/W3DDevice/GameClient/W3DView.cpp:1766` проверить вызовы `setFadeParameters`/`setViewFilter`.
3. Проверить, не остаётся ли crossfade/overlay на alpha=1 при отказе фильтра.
4. Для WSI-ошибки `SDL_SetWindowSize` (`decoded-vk/part-185.log:2710`) проверить DXVK SDL3 WSI/`SDL_SetWindowSize` в используемой сборке DXVK; в текущем дереве это submodule/патчи, а не `W3DShaderManager`.

### Этап 5. Проверить Enhanced-факторы

1. С бэкапом: Vulkan без HD-архивов (`!ZHE8TexturesBaseHD_*`, `!ZHE8TexturesCivilianHD_*`, `!ZHE9Textures_*`).
2. С бэкапом: Vulkan без ReShade-файлов в корне (хотя в этих логах они не загружались).
3. Сравнить `Options.ini` Medium/Low vs High/Ultra; зафиксировать, какой пресет используется при сбое.
4. Если сбой только с Enhanced — бисектить архивы по группам: INI/Language, HD-текстуры, W3D/Terrain, UI.

### Этап 6. Проверить драйвер

1. Сравнить Qualcomm ICD и bundled Turnip 25.3 на одном APK.
2. Логировать `driverName`, `driverInfo`.
3. Если Turnip не активируется, проверить shim/`libvulkad.so` и выбор ICD, а не менять DXVK.

---

## 10. Что не следует менять без дополнительных доказательств

- **Не удалять Enhanced-архивы и ReShade**: доказательств вины данных мода нет; GLES Enhanced работает.
- **Не менять версию DXVK/Turnip наугад**: лог DXVK v1.9.2, исходник v2.6; это разные сборки; сначала нужен контрольный эксперимент.
- **Не править `W3DShaderManager`/shader gate/фильтры** только из-за `[ASSET_FAIL]`: отказ обрабатывается fallback’ом, а не доказан как причина падения.
- **Не менять `Options.ini`** как «исправление»: оба лога используют один файл; текущий профиль Medium/Low — `Options.ini:39,42,49`.
- **Не смешивать GLES- и Vulkan-логи** как один A/B: разные APK (`com.generalsx.zerohour` vs `.enchance`), разные CI, разные lib.
- **Не считать `present=1.00ms` доказательством видимого изображения**: таймер present не исключает чёрный кадр.
- **Не считать корреляцию «Enhanced включён → сбой» доказательством причинности**: оба лога Enhanced, GLES работает.
- **Не выполнять** `git commit`, `git push`, `git reset`, удаление/перезапись файлов, сборку APK или запуск игры в рамках этого этапа.

---

## Итог

1. **Enhanced-данные** загружаются в обоих запусках; GLES с ними доходит до главного меню и 3D-shell-map. Это сильный аргумент против версии «Enhanced сам по себе ломает игру».
2. **Vulkan-запуск** доходит до того же меню, но **все D3D8-шейдеры не создаются** (10/10, `hr=0x8876086c`), включая базовые. Это подтверждённый backend-дефект, вероятно связанный с D8VK/DXVK v1.9.2 и активным Qualcomm-драйвером 512.502.0 / Vulkan 1.1.128, а не с конкретным Enhanced-ассетом.
3. **Чёрный экран и перезапуск в stderr не записаны**: лог заканчивается штатным background, tombstone/SIGSEGV/VK_ERROR нет. Точная причина black/restart не установлена.
4. **Наиболее подозрительная связка:** старый D8VK/DXVK + не-Turnip драйвер + возможный сбой presentation/загрузки карты после конца лога. Альтернатива — баг конкретного `.enchance` APK, которого нет в исходном дереве.
5. **Для доказательства причины нужны** logcat/tombstone того же запуска и контрольный Vulkan-запуск без Enhanced.
