# Data

This repository does not carry its raw inputs. The files listed below were present locally when the results in the README were produced, and were deleted on 2026-10-12 to reclaim **2.24 GB** of disk. Every one of them is a download from a public upstream source, so nothing unique was lost.

This file exists so that a re-download can be *checked* rather than assumed to match. It records the exact inventory, not just the source.

Upstream sources, with links and licences, are in the README under **Data**.

## What was removed

2.24 GB in 64 files.

| Path | Size | Files |
|---|---|---|
| `data/raw` | 2.24 GB | 64 |

## Restoring it

VIIRS night-lights rasters (Chen et al. harmonised series), World Bank GDP and Freedom House ratings. `data/interim` was kept.

## Inventory

`data_manifest.csv` carries every file with its exact byte length and a fingerprint. Files of 32 MiB or less have a full `sha256`. Larger files have `headtail256`: a sha256 over the first mebibyte, the last mebibyte and the exact byte length, which catches a truncated or altered download without rereading gigabytes.

| File | Size | Fingerprint |
|---|---|---|
| `data/raw/chen_viirs/zips/2015_HasMask_Version1.zip` | 126.06 MB | `headtail256:bcb5a28264b6316ebec0cab72b1746216147b2438cfefa3f73f56e83b456a270` |
| `data/raw/chen_viirs/zips/2017_Version2.zip` | 104.91 MB | `headtail256:aec969136c7c60682e3c629e3d3b03bb32e16545cca6109a7a88654edc8c2433` |
| `data/raw/chen_viirs/zips/2024_Version2.zip` | 93.95 MB | `headtail256:a8031f6b62d3f72b8f715cf585ac2d8595060b54c39d9ff19f1c738f3fded0aa` |
| `data/raw/chen_viirs/zips/2023_Version2.zip` | 90.77 MB | `headtail256:45ddb2a5cd1870d2bac59ba4f7ebab2cb902b032526b07e1e6baf23a6fd9150d` |
| `data/raw/chen_viirs/zips/2016_Version2.zip` | 89.31 MB | `headtail256:6324893c68c063600d502011d332cf9c4c520f473e1183d648ea536ae03d4ce3` |
| `data/raw/chen_viirs/zips/2022_Version2.zip` | 88.54 MB | `headtail256:6ea1383b24031f7d05ea2859e700eece91007c0226b44ea0e1747bcf9006444e` |
| `data/raw/chen_viirs/zips/2014_Version2.zip` | 84.65 MB | `headtail256:6b19f79f7aff62c2c3e8f89aa576392ef67530cd61fae278f84d32669caeb184` |
| `data/raw/chen_viirs/zips/2015_Version1.zip` | 83.38 MB | `headtail256:9f598006080080ca0fd062230ac2875368e81c0426d5e39bf75b7ef305f3f561` |
| `data/raw/chen_viirs/zips/2015_Version2.zip` | 82.07 MB | `headtail256:fd28de2e616838b9d411208677659584460286cfd9200b7775bde4b8fe88314c` |
| `data/raw/chen_viirs/zips/2021_Version2.zip` | 81.73 MB | `headtail256:d11bdc969e7be31fb14f0564f3fd6a959442bb47a6e5de46fe09b785e51a95b7` |
| `data/raw/chen_viirs/zips/2013_Version2.zip` | 81.15 MB | `headtail256:2ba606ef2d77a4f544fa797b6d93179442bd0a6d674d000eb2f0d169b147cee8` |
| `data/raw/chen_viirs/zips/2020_Version2.zip` | 78.60 MB | `headtail256:b7f87f823e57b2e463c2281433cf0f70411cf1afe7ced9a8f6e8aaceb17a19d7` |
| `data/raw/chen_viirs/zips/2019_Version2.zip` | 77.90 MB | `headtail256:b9c814fc42f93f1f9ee0e1627a21d350e1621cf1d746d2adffc7be6e0124b014` |
| `data/raw/chen_viirs/zips/2018_Version2.zip` | 70.79 MB | `headtail256:1f5ecc4e9e88857735a72665897376e9d16c7c1bd1ef60ce04ec7bcf977dfa2b` |
| `data/raw/li2020/DN_NTL_2013_simVIIRS.tif` | 38.97 MB | `headtail256:fd21bdf3df95031bd037b039a5eba3700a60a7ba4d77046987e8805edb15cd8a` |
| `data/raw/li2020/Harmonized_DN_NTL_2010_calDMSP.tif` | 37.04 MB | `headtail256:7d92078082a52fa4cca7763f1acac67ff392d76ba7e33c12d8258f808dfa4779` |
| `data/raw/li2020/Harmonized_DN_NTL_2011_calDMSP.tif` | 37.01 MB | `headtail256:c61a234ab2318921557965b13534fc8a20dd86e16b4dbd52383a64eeeb8d51e1` |
| `data/raw/li2020/Harmonized_DN_NTL_2012_calDMSP.tif` | 36.43 MB | `headtail256:c541f20357252fcc1fe2fa7f07bcf851264a21482b97c8a788c319ebd22c71ed` |
| `data/raw/li2020/Harmonized_DN_NTL_2013_calDMSP.tif` | 36.21 MB | `headtail256:722efa7c6673fb8fdf9c287570653bf464fe3f76e7c18787e2133e9b483660a3` |
| `data/raw/li2020/Harmonized_DN_NTL_2008_calDMSP.tif` | 34.68 MB | `headtail256:26ed6a7d6e0ab9da43650738e1ea060b6af8059f85c57053a888031567c0ea74` |
| `data/raw/li2020/Harmonized_DN_NTL_2007_calDMSP.tif` | 34.55 MB | `headtail256:f90488795207576ca9993c89313814a68fbc5bc735a35861670cff1dcabaf9e8` |
| `data/raw/li2020/Harmonized_DN_NTL_2004_calDMSP.tif` | 33.35 MB | `headtail256:14785b58ce215dbb61fa645e9ec34cd8dc7aa640edb9f04f86dd656c7ce8bfb5` |
| `data/raw/li2020/Harmonized_DN_NTL_2009_calDMSP.tif` | 33.23 MB | `headtail256:b63206075578f6096e9caa5cc511ab7f1702f48686062a1ecb654f106768fa61` |
| `data/raw/li2020/Harmonized_DN_NTL_2000_calDMSP.tif` | 32.81 MB | `headtail256:a61d4fee1a463826b4c20945af139480be732f0af00793b6a6bf16792dbec813` |
| `data/raw/li2020/Harmonized_DN_NTL_2005_calDMSP.tif` | 32.74 MB | `headtail256:c5d12cc01a9e6596844ce0faf0de6c34ae203839d1080ea01601d737a548b4bf` |
| `data/raw/li2020/Harmonized_DN_NTL_2006_calDMSP.tif` | 32.69 MB | `headtail256:ae4fc03590b894b9c0f3438647c1c8e31eb545fc247f4863c5f0952fc5b6bb4a` |
| `data/raw/li2020/Harmonized_DN_NTL_1996_calDMSP.tif` | 32.65 MB | `headtail256:f4f372174faa40d918398f26ede058f52180a8d1d786991e09d8fd52f238e968` |
| `data/raw/li2020/Harmonized_DN_NTL_1995_calDMSP.tif` | 32.42 MB | `headtail256:e0883ce18cd77f44fd8a037fd37b46d80f60c703af1b3563903969bf9b715991` |
| `data/raw/li2020/Harmonized_DN_NTL_2001_calDMSP.tif` | 32.40 MB | `headtail256:8a4ab057c4ae85be634fef9420c173cba52c3d95424a4c9a1db21071eb391e12` |
| `data/raw/li2020/Harmonized_DN_NTL_2003_calDMSP.tif` | 32.30 MB | `headtail256:2916b41a0bcad7e1695e3dbbacae84d08406a017e0bc997ad1787043e8331ddf` |
| `data/raw/li2020/Harmonized_DN_NTL_1999_calDMSP.tif` | 31.94 MB | `sha256:da84e6ebd9287c026ec8a7cfa5bb3052dcc1012c5a07a26b76c0c4125b6ca874` |
| `data/raw/li2020/Harmonized_DN_NTL_1998_calDMSP.tif` | 31.69 MB | `sha256:c0f57cccae6e3ac49d411aaf9faf59ea34e87f56d6e4f97c5ef316f0f9098a95` |
| `data/raw/li2020/Harmonized_DN_NTL_2002_calDMSP.tif` | 31.48 MB | `sha256:c79bbb0014dc8d6d66544babcefd25f9a556849efe31a553ae2078b8b3dfd52d` |
| `data/raw/li2020/Harmonized_DN_NTL_1994_calDMSP.tif` | 31.28 MB | `sha256:49254234bf54875f0ec5177361b53e20660378c9a9090429118b6f4d76948e58` |
| `data/raw/li2020/Harmonized_DN_NTL_1993_calDMSP.tif` | 31.25 MB | `sha256:7bde6c215dd64f48bb030b95a2733b349eb797015c73a40e8b9672620b5c8e65` |
| `data/raw/li2020/Harmonized_DN_NTL_1997_calDMSP.tif` | 30.54 MB | `sha256:63ccd5e6ff6600e3285f476d9db5f3b74070506a1ea792e8575a6537eaeaaf08` |
| `data/raw/li2020/Harmonized_DN_NTL_2024_simVIIRS.tif` | 30.28 MB | `sha256:a7fc013c99a2e4cca4fa0472198b2ce53f97a87d070ab499dbb4c2933bc8a31d` |
| `data/raw/li2020/Harmonized_DN_NTL_2023_simVIIRS.tif` | 29.54 MB | `sha256:0158178834e45b596e7f21f7a8bb0621270e22444ff5520624be6a53bf9d2cf7` |
| `data/raw/li2020/Harmonized_DN_NTL_1992_calDMSP.tif` | 28.86 MB | `sha256:0769de05f9b8db661fb498ccd4fd52ab7c2f510e8822bd05a5ec4888375e1136` |
| `data/raw/li2020/Harmonized_DN_NTL_2022_simVIIRS.tif` | 27.44 MB | `sha256:864f8423b7c192a43e25e9f3fe532fe9ccd4fa099feed3489e9f394781e368dc` |
| `data/raw/li2020/Harmonized_DN_NTL_2021_simVIIRS.tif` | 27.08 MB | `sha256:8a5543791227926ef67452df11dc557b51dc113df64d62ea15e9db1deb39797f` |
| `data/raw/li2020/Harmonized_DN_NTL_2018_simVIIRS.tif` | 24.43 MB | `sha256:03e787fc1eea462f46d3c88d4935cd71c5cc381289dca8ea101a100f54091319` |
| `data/raw/li2020/Harmonized_DN_NTL_2017_simVIIRS.tif` | 24.42 MB | `sha256:502116867984f7ec7ec085f27ed5d09d843323a811e238ce29ddcd35d569da9c` |
| `data/raw/li2020/Harmonized_DN_NTL_2019_simVIIRS.tif` | 24.35 MB | `sha256:20bf7432ee02268791621ae700b291949e4a3b4ae641446aadc7525c2047b42e` |
| `data/raw/li2020/Harmonized_DN_NTL_2020_simVIIRS.tif` | 23.84 MB | `sha256:099d73bb65c7f399feec58cf28a9f119e2e9bcd339be03b03f2b0c5860ab466d` |
| `data/raw/li2020/Harmonized_DN_NTL_2015_simVIIRS.tif` | 21.40 MB | `sha256:be4f2664b820805e275220b4f12f64ee0dd4026f34a3358be2d6121f20d7602c` |
| `data/raw/li2020/Harmonized_DN_NTL_2014_simVIIRS.tif` | 21.22 MB | `sha256:f785e5093e6a133f012589200de741c935f1039da0b157ef5e4ade8e9b866694` |
| `data/raw/li2020/Harmonized_DN_NTL_2016_simVIIRS.tif` | 20.82 MB | `sha256:2bd518ac99d327cdac7525a7e71afe38312013e1c95bcec7a30c752fc6419966` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.shp` | 8.40 MB | `sha256:7ce119ef6342e43cff7c0c3004e0911ab7ec1988a14734372031d2012180e7bc` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.zip` | 4.70 MB | `sha256:ce1ac7036499a0edd641fbc093cd209a98f96a49d2eca8480aaacad35138a7f6` |
| `data/raw/wdi/wdi_current.csv` | 2.28 MB | `sha256:2b4e201c329afe1b44eb13d6e0700ea468387b9895d301aba50f72487333f9e2` |
| `data/raw/owid/vdem_libdem.csv` | 1.02 MB | `sha256:8385cefc4a2feb8e3932b5ab00c6b91f69d55e4483e6015c235669f16fdfe261` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.dbf` | 857.89 KB | `sha256:c5dbd3dd5fd7e2ef49051fc88562c03819e8ea63a382642df6eadd1243bf4b49` |
| `data/raw/owid/vdem_row.csv` | 631.94 KB | `sha256:29e29c5f992d62684b3ef18a4ae48d3b9fc466650d588fbaf27860e1f89a4e41` |
| `data/raw/wdi/wdi_201411.csv` | 619.14 KB | `sha256:5d87fc7be512c450bb50399bb49e191b564975b8a3eb0b03d1492112d1f87fc1` |
| `data/raw/freedomhouse/All_data_FIW_2013-2024.xlsx` | 488.05 KB | `sha256:3dfa43b074baa2ff0fb353bb53e8baccea1065a91c8490a8c3b97bef67c44205` |
| `data/raw/freedomhouse/FIW_ratings_1973-2024.xlsx` | 197.61 KB | `sha256:a974e6fe8ce866745b08008e4427c72c0c8798c3e051135c94024073a2b04c81` |
| `data/raw/wdi/wdi_archived.csv` | 106.74 KB | `sha256:63089652f9369db86cb528f457256d65e8c6cbd73e2cd7898e40ccf47bad8f47` |
| `data/raw/chen_viirs/dataverse_meta.json` | 64.14 KB | `sha256:6e9f5f2cccf4eee3a297da3d7209dbc8454f0efea5d04aff87e5908934d650a2` |
| `data/raw/wdi/countries.csv` | 16.77 KB | `sha256:084a01a1a631fac5d612730e9adb3c28ef0d0c97b999332051b3722e03f54de4` |
| `data/raw/li2020/figshare_meta.json` | 15.39 KB | `sha256:bdb2e57669f1b2a245f92a3027d1c0b4ac7fe27b7f9845d8f61881a95b4278d8` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.shx` | 2.11 KB | `sha256:ca19ec112d054c77bc8f7ac00e3b110d5dff32cc9bcf4cd1b8b66bdd0f611d32` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.prj` | 145 B | `sha256:a02a27b1d1982c8516d83398e85a3c8b1aef1713c13ef4d84d7bde17430c07c4` |
| `data/raw/naturalearth/ne_10m_admin_0_countries.cpg` | 5 B | `sha256:3ad3031f5503a4404af825262ee8232cc04d4ea6683d42c5dd0a2f2a27ac9824` |

A source that is live rather than a fixed release will not reproduce these fingerprints. Where that applies it is said above.

