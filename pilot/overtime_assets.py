"""Private Overtime registry projection. No arbitrary URL, path or repo reads."""
import json,re,hashlib
from datetime import datetime,timezone
from pathlib import Path
PROJECT='flyingdurian/Overtime-Restaurant'
REGISTRY='assets/registry.json'
HEX40=re.compile(r'^[0-9a-f]{40}$')
HEX64=re.compile(r'^[0-9a-f]{64}$')
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$')
MAX_IMAGE=2*1024*1024
EXTENSIONS=r'\.(png|jpe?g|webp|wav|ogg|flac|mp3)$'
CACHE=Path(__file__).resolve().parent/'overtime_media_cache'
# Exact rejected roster packages and incomplete replacement review; no promotion to game gallery.
INELIGIBLE_PACKAGES=frozenset(('7634c809b273df20884f03bf33c2526497b1cc43df8a127101fc094839b27678','399af795462edfecb76a3019f21f50fdffdd1e0039e486a77982480ee88a1147','8b305a7bdf7515db3b65eae6b5fa630a39751706eb455dbc173d5573c8d082c4','d92b6a09a5d83db255446e0367a59d73dbf2849123fcf2ff472db23f3f95c439','197e3d2129183c70efcb2cf06166d7f6e99e61beb7e6af1d926136c6a7299721','a83fd4669c744cb0c66060c459f604ac945d0bcc8a67a8e76782100f8fe340f9','73a7d3371a9616f16212b5d87461b7ba04624d4d0b82d95506d9632ce4b87019','d73af9cc6d0f4995d4b5d16862228f25c901b840a6426fabeb23ed24ae39fd8b'))
# MOTION-06 revision hold: 55 exact rendered/frame bytes; MOTION-07: 4 verified diagnostic images and 5 specialist-reported failed-source hashes (precautionary deny only). Never shared approved neutral bytes.
HELD_MOTION_MEDIA=frozenset(('12e9c3513c8fffc885349a8c172ef7589170629436c3fd75cbd2f887dbb9bdb2','6bf6adf96a8d85055e5645f6ea4c1d4418bda2663d0193654b672a89408cbdd4','deb6b83f6c92f033377abd3fe53695e536540bed40eecbd073bdc3a44813498e','1a81fc5ef367f287ef3c691a4480797427c23af8d576a1345cdfc88ccacc77fc','300b3f0d266d5003409097f132c1037d542e1dc875ed7ee2b638c8b7cbaf2aee','0793f11bd8fa9a390714b9d7a48bae1c3dfbd8071930b6a16e647b046fd22072','8577e23d96f4eb17ca2ad87a39a489b7900ef6c2c5388b0cb5270d9ecea9c784','ea8bd798a7f0af9c9655ff8284f17098c0e5c55b1826240c83406216594f0437','c6d7cb836186efe9a038a19ee6ed31716ce058e87179c0cd6b49e0ceccc8d478','62ecb10efc096aabde7c3e2fe978db56aef56aef825aa155bb1925daabd228ca','8d13378c663fadc191c7e382c1c02b8fcc131dcbc27c699a3ca33675c32a12d4','86179682804c042f9a4ec5df2e83be3d358a28165ee2069cf2602cb171859a87','cc1da4cbc62c94d57d019a6a50b18c5e00f49000e9de84b0afe43af9d62c1b01','41b63d33476fe2b79fda9132a5aeb5316da416037710fde066d7ed3288a73bb7','d5de30177273b73a155b66891766d0cf23dc4e881fd36bded30bd66342db2690','d7c4c7e627f384b6881d3a24d15697bbff31bb492d4c491bbac8f408d9d13010','0573d648781a1b3ed4538e88b6aaf8ba90589f57af5b18a0849389580cdc21e3','0baf4e87c23510839efe11842d0971c18f90a9474e7bf19cc82e4d6708f9e897','0cfcc6a52fcb263365a59e65c91ffc582c7a8744e508a34faa6c26dd9ad6ddcb','2594e653fa659bbf9752eda85b86a28174002cb7505b406c14c52256afac6b30','2718e5794e75849e350cbffde62fc788fa0ee4a225913e6cf3b2b7c1481c5559','2eab82adc29f3419e1ec88e8e77543357afc0b2dec15e49d6ecda4be2e0062a7','33417e699ef73d83ab4f43c356174fe1285af2cbab51527fe05f328249c7f31a','38e4e211d0b6f74acc1c567e0e650b0b5d44fe88606622bf05bb3f29e1ef71c8','3b17b28e584883a1f8014e327b79e167d5c1193f3f5f0bd93c505fe46f99ddcf','43c6583b93dda84735a775ea7f0befe6c646319d8759c4dc1ad717f9c16655cc','45a21537d724308883f7d0b057223e6301a7b8b9b49be0873b2a3bcc5ea65c34','46c8af4fd5a2687edc9585892da8fbd91aceaccee1c3bfb9912fe8339904be9a','4b54f53136d08d95e5c7e045e15020d9420b565b8432cc3f24bcfb3a24b14bc0','4d815ff48a9ca57f3951d31ad01fc2744b3cd0e3904f7abc1fb3ca2278e36c9e','57ae5269dde1a8c9ddb04bd236cdec0844cd4d0952bf01630963e74a526dd6d6','6cca9655a478ca2239ec0b1c4ffdde54e03c87d3ea47d4c9fd45b120dc561b71','73ff329534e8e1a2aa86b14edec60a09a9a5f7174372db59abff6ed414c69090','7cc56617ff311ef0b5368a658195572b9acb849b6dee48237c18318aee769902','8265f5969e17c5d8100670a61b462e3547d15b5d192bf704fd49dede52b53ede','8bff8ca3f8f4aeeb762847f3e0cc0f0550aaae9d0fef1098a17d95d91dc9a39a','8d3d1127bb1657be866155d4c7fb4d150e58d6d49b6e706bc0f55ee881c3aa3f','8e38e2a633b284ac17c8c162ad1062ec0e52b9a60cc239c92f21c19f81bbe09b','91899a617513cd6d662dd9bb836df2600935af1bddb74665883634e08eb82c54','938747b32f1397f5192962acae3616881588866e06bdf80dcd97a5f7a96bb565','95d6d053cceaaac4423ecf36d176cc7003014a08c986ffd91fa0aa6f6e21e666','9622b26541c8e0eac700952a674f8b9521d34953eabe7bf0c0457004265bd170','96c82199c90de22c40897b24892d988ae915668e54678324be928ce9f0a04148','9dd292f3c3f84d55aafee93b65bfd8cc6bece0a7c7ba376b773435cff7f0e997','9f90133271ac6bfd61de14041f7f5bed189848297755834279a7328df39671c5','c157cbdd6f57023dac1a702bb7ba491d29e0fbc32778d2a42124982eb673dfe0','d0b522851e9836cac363199c16d999bd2d1908ac707aacdb26d5899493649e46','dd502d0953a6bcfc4d46316b3f54720de75870910abb78962f5d3f37cda77659','e19ea7019251b4e4a4a512ebb81d6e4ba15633b748fa77463d66d655611ea197','e215d29c1725ac5471557316ad7faa1b5a28b071d6e0238962eb934eb96c79a6','eb01ab1422fa8422e15eb0891fc914b97f4196f6fa74a1e9ca07b6156f32df76','ed2bc71c8846a70c3f182fb8853a9ea13a812f3b5e787ced38b89474fc5a09e3','ed51a1f483948636592376210840f1addf00da1dded4be930060c23b984272fd','f190c16c05a09df8ea8f5c439ff2b4bb51a69826a29f5fb8deec2b6f22861769','f5ec2307952f53ea2937dce1118757f1a0cb286b3f9e48245cbf95ce90303600','3b2a821312194e3b4f4c6b4a43a95eae883f4e625bad43a2c2763b8d46d96a17','8b32b0063b42d93ca26d97259e3ddc27acbf96b3558f35aeb89b85ff2a19b86e','c7fb3d423e1201561b7ba3f522de1a7e5b4fe232cdc34727fd6dbaa8d80e0051','d9a08c6919ecd54f01d92a1d85aa06db6beda730289f85c9c1ac14e7d727c8f6','f6e54fd9891fd28ee9651e1b857008d55d2bcb95573d77acd87e6110ac340a2f','8669fd619fbbc5c4dff74f95a931c4c6a0c30a18e4403d37b197350756d96397','92c5efc819d9386d165aff391f60dad677c092d8537b8cc5965585a588ec50c4','d9050ebbba2f150109fb7c4d61f6edaa5a1b84f4f39b97c562e1db6583f5035e','aa363e8e815df4b9956fb17c5f12e9b07de8fa01b4ff727c48f65accc7b3b8a7'))
# ART05C Director revision hold: exact FC/UX source, native and review proof bytes.
HELD_ART_MEDIA=frozenset(('0131288cfe7d1b10fedbfb6af2646af5e9b46c1df7ca8c43af4b7cec46b6ab58','952c3b1f8f57cd0a0262cf3b94b089351375a3b25dcf02ba71b83fc391a8ce7f','661807ee0b302a922b5c7fc9b8d556abed2069036ce7f05bded870b3688594d6','000e4f1ed3d189927c8b283ef86cbd34f98c007ba3d6f8b17b8ef9cfeb00238e','90e6b2db2b59de84f331b4170e23830afc98f40842e7eee10c2ef5aa19a374c8','f400e08f7e1bbaa4925ad387efb29520b8b269149d944d5d06f0f0ec93d99565','faf2f8d8acf2877be8219e0732d7eef711219d62add40af460ff239c44ef66e0','7b0845c22d999d999a3a8237f55135231b1ea84972dee1ba093fb2928553d19b','0a89801e280b85f748cbcd3897807b307589ba8a6191712ca85817b8745a4038','1af211c9b2dcf017d416255ee46666e20151e352224c997c57c9749a00fc1101','58963d0b2688c23bd1fdd632e372cec94d25eee9a47d61304bbbf2519b068d8d','4f6842849a34661b531ecdc35d5e3ac99b4e4320ba3f82a1bd9e598a5973850c','82e7b566146239cd91e200885b11157a8de08fd8e39182e5158c2b6158b1a3e8','538e419b60639d4fd7192ba1b7e8e4235a303dbb6c869afe714b00495929ae61','64d474d60bbe3d613cb97ab7bd3ebc8c443a00d8e9900077dabe8f1a897a11d5','c409af489d5adace39cedb911e47279e3f91f879519f4cfc9b675aedf2e88428','107f609837ca19374d47f8894b20148810f624327d41257756a75752d224461b','6acbcce01193b5e02f6a47a6f14cb3857e69e26757fa85d36232c343e62b6ac0','5624440d54bba6ff03404d09e5be14d474b619c12a2f49a964069f8d16b8a7a1','21b4ae4cea95410dc7d7d33e87bc76b62e0e1ae8d1abbc7c56843150edda8bb9','50726a8f7f249feef3e9c5a109d680362be40572918bbf57950f192bb0153457','dee62f2f001fcb463c83f15f9d9dbd2d325e745510615c6004a85167794f2b6b','80f2b738ec021af064a5aa38a5e0cc6cfc88d5c09966631278fe49e9b3cc8099','839c88a18b43c0b3b05adbd0584df8970ea40771efe4854b666a572a2d6f62a7','df9ebe148252865bc364c38f2092f7557b578dc2fc1fc6571a103faf5910ec64','1a2efeef7d16a7b201aedc83cbc7a339f2a9f6eb96eb4391bd5370336e6cc564','add707d4dd9957472821a9465c70697193a2fccd3af437523d1cce439e1e5e8a','f9ebf7fe4121a6c7b6a31f0ba56f5884757c1c353fddb5427a99e5460753e7ef','6a7e061011908ef0fd90a80c856908e85f8dc72eef0b9dcec4be753153c76fa3','8e0b6020d2af2ed7dc07b357a6f4c98c07cdb64a1d5ee261503a6b8e4a6823d9','debcafdc32770273f14c55d8fe57b75ddc69a26b19a2250541004a10ce7c90b0','131496611e8a9c20b02a39a67e0cdd4b01b8791efb826c0847d1899d791a5fdb','6c5ddb49223aaf14b3495f1889f79729183fbaca352fc6b876c733aaa0a9aff6','daf4fdcd42f349c97e761b625c29229b729c73bc2730d927dd9b3146d51f41ad','739b4d7225eb2e4ff856cc0f5cc554b49b4386affb7342f9c12502ab1d478d0c','9259d8f9d1398ee39c1741355148c12686f2a344e3ad3da3c2ff0a6e6aaf074f','183e08fdd33f65a8d97e5bc4ac3ad863f4e8218518d45a382e20d2b053fc91c3','bf89c9c77a7f5e782293834982ed192d2b7d103ea8756904b8a82f78469727a6','26500e6ad23f3506937d5b6521d2cc29cd560725dead54b8942285848ea225ef','094cc3ab35fce575382d00fe565158de1528659bdd5813b233374954ff4683d2','8227d82630c03ab2801f241625a07c68cf655c322e6d5fcb1be396c3067edaa6','bbb627a76a8dfaac882f853dcad998afb23d0be7d050dc6ab40b1b0b62a22ff8','8fe1e1db81fd002ca7509eabde9c91abb2362a121b9ea6be1bb6842a90b0a9d8','f977afdd46c1f966077cc32d5d82cb72f4c14369a39821bd5bd5cb6a96514b7c','3fec9c932f40088680e3399703a37ed7d394285a461d661b6110f5b1353e0c17','4bc53eb7ca8f80e68c9617fd1f254db04693a3610ff9042d8c40d08cf1b82945','03d63229011ec9afe8f17d3a308151da2f9956f59bc1dbdd7701f64d2260f8d4','13ec9be9007536f715f97791891f33dd6298af99005d6c58f848407003b79d4e','d7fb61e591975c9ff805cab2ee81d07496ee92fc3c3c716db5fab1ec7f88c3ca','15769bc1f3aa912e4d9359828fbfb8d41b6af27d3cb8c18274b6a3b897ad0a76','34c0ad9264e58adb37cb92b415a6afee807b637ff21bfe3c83d620bd7d2ed897','d162ce4c6adb5e77b87552a1e6f034164e248af7d8005f758e7998b7b1a92d5f','9bce3e67fcdd26a5e53c6cf7d04a863f6aa0aab9897e1b14b143a4d2b7b47487','247f023be72591c31ae24609e354969d56c5e21144c3dd6f1ace92d5c6ed0e17','afda2da61c9f46b397eee4b17cf9729a285d575345a35dea87f53371bad88432','2cdb83df99822d7c88d33fbdb3bb61ee15b4d322a4e927d5e34a6807b39b3ee6'))
HELD_REVIEW_MEDIA=HELD_MOTION_MEDIA|HELD_ART_MEDIA
def hex_value(value,pattern):return isinstance(value,str) and bool(pattern.fullmatch(value))
# Exact independently verified PILOT-06 captured media ledger; no new captured derivative
# is eligible until its member/archive lineage has been reviewed and pinned here.
CAPTURED_MEDIA_PINS={
    ("kitchen.ad19.painted.review","AD19-kitchen.jpg"):("ee4a267e76ad02f6cdea78ec5dc9fbde59acff62a706d93b9175a461a527a56b","9f6ecbb2de2d87d31c9f6e38701564b4aa7cb6d5",81579,"3f7cd7ffb8de64eabf7ba8c2783066f0f1696c14bcfde27c053459cf1f6a5454","3cd5aaf4d2f009ac016f3cd07b431e44d110fbe852c5c39cec2a82538d726168"),
    ("library.ee15.cart.visual","EE15-cart.jpg"):("17154d93589478078d1e18d3292311523ddaff67c48743b6372f6623057addce","25fa4f226047a3e3882d6988cf982c80983e5e1e",170843,"8521d225376316a367819d27272c0eec6e5da7a0c02e07ac7253690e11f9621f","49de27c9c071c2e93d448ecce85ca27a36ea192c68e90714614896c1a6dd0b11"),
    ("review.ta17.ad18.three-row.painted-stage","TA17-three-rows.jpg"):("856b2d16d7559e42fdccf63c1e0101cdb68f0b97993c6505bfa81ee1c676cca6","187137043b741aa38f85e7e4e263ab914eb924da",90949,"fa63f88b1ac7b524aebc6a387c048cc782291ed55f22f5736f5d60c234e955d7","5caf2c3fe8bae9cbaa1f80faaece472c409bfa975a8a686d37f0d91d74d53214"),
    ("review.fc13.ad18.front-row","FC13-character.jpg"):("c181a883375d2de6f6d3568b89a4966cfe8ba926b2115ecd66fcda87eb7e2dcd","b94d668a015ee676bddaea01f7e07c5bde2e61a2",90040,"95a6fc7c2a8c093436d66d7e7a58af0f0694ddc103031821dc15e4db4d1c12ea","7a8fc09f50e2817c3533662e1b6660de6210edf10ad1d88db28fe6f4c6ffd4c4"),
    ("dining.ee14.ad18.painted-stage.review","EE14-occupied.jpg"):("24a6ee4b0cf1f298920a1f011b97a85a92be2adbfe975379824909403de55c89","7a63498fea8a268531c5e73192bf4f8616e6d184",191691,"f59d7df6b7ee5bf71604fd6fa8572b3c32b08accfac6685dd75a74a6bdf3e65f","8e426f6c09de4532f8983109f4654a168e87d9713512b2d5e2be6f21423dfdf4"),
    ("cart.ee14.option-p.review","EE14-map.jpg"):("37c7d53f4339e8a3c9bb87d93c06e9cbd9db69e4fd3791cbac59fc5c0a58080a","f1cd403247ab7da4020c261d00d3fa8c4add2c8e",156059,"705e6e634403b281fe837f1a314e4c1c7d2fe7403f231c183e8e126e2261b828","63ce22a198d40ddeb9d8a6533af5e06b70ee231a4f83f1e03df0fb252a64a76b"),
    ("dining.ad18.ad14.widened.plate","AD18-dining.jpg"):("94990c9faa336d76a5c5837afa8fbb993e055e37f8c8129720ce908553f02b02","06fe7156a5f667175ff6f27522ad4def788e85ff",171192,"ca475ca335d6c4b26a3a7811771ccfa83f8cb8cdb919ec094f392498b5c8f1ce",None),
    ("review.ux15.ad18.plate-surface","UX15-interface.jpg"):("13aac51203754129faaf6016483c41aa766115f0b8d42895154655c6cc743ec0","08c363037ff2c0de979d6f2c6eec91ce3cf2bffa",119714,"54767593445ee2787340243abc32b830257de881518fab578ce09ab36ed12cbd",None),
}
# The capture snapshot revision was recovered from the immutable PILOT09 seed header;
# canonical source revisions below were independently reconciled with that exact
# Overtime registry. The two Library-only receipts have no canonical source revision.
CAPTURE_SNAPSHOT='b91b09425647666b06940f56993aa6072ac0fcad'
CAPTURED_LINEAGE={
 'kitchen.ad19.painted.review':(True,None,'kitchen_844x390.png'),
 'library.ee15.cart.visual':(True,None,'cart_visual_decision.png'),
 'review.ta17.ad18.three-row.painted-stage':(False,'2349203cac25dfecd58d7911cee2c4e41e5e0c3c','review/three_rows_happy_844x390.png'),
 'review.fc13.ad18.front-row':(False,'0ddbaf8351b72635b56e900ee6e85f199e23bee7','happy_844x390.png'),
 'dining.ee14.ad18.painted-stage.review':(False,'70aecc8c963ac862e5a15bbdcec351713b90618c','occupied_3_rows_native.png'),
 'cart.ee14.option-p.review':(False,'c4afb8f9fc9941d7a22c3d440e3e4b9744119b3d','cart_map_decision.png'),
 'dining.ad18.ad14.widened.plate':(False,'b7832e050aa80697d253434b454d3beeb4141d62','widened_ad14_diner_aisle.png'),
 'review.ux15.ad18.plate-surface':(False,'f17a07ab64e6a93bc55954db53e83aa8ca36ea60','UX15_AD18_plate_surface_review.png'),
}
def eligible_member(row,f):
    if not isinstance(f,dict):return False
    if any(isinstance(f.get(k),str) and f[k] in HELD_REVIEW_MEDIA for k in ('sha256','source_sha256')):return False
    sources=[f[k] for k in ('source_sha256','sourceSha256') if k in f and f[k] is not None]
    if any(not hex_value(v,HEX64) or v in HELD_REVIEW_MEDIA for v in sources) or len(set(sources))>1:return False
    archive=f.get('archive_sha256')
    if archive is not None and (not hex_value(archive,HEX64) or archive in INELIGIBLE_PACKAGES):return False
    if f.get('storage')!='archive-preview':return not row.get('receipt_only')
    # Captured derivatives require exact package/member/commit provenance.
    pack=row.get('package_sha256')
    if not hex_value(f.get('preview_commit'),HEX40) or not hex_value(f.get('source_sha256'),HEX64):return False
    key=(row.get('id'),f.get('name'))
    if not all(isinstance(x,str) for x in key):return False
    if CAPTURED_MEDIA_PINS.get(key)!=(f.get('sha256'),f.get('blob'),f.get('bytes'),f.get('source_sha256'),f.get('archive_sha256')):return False
    lineage=CAPTURED_LINEAGE.get(key[0])
    if lineage is None or f.get('preview_commit')!=CAPTURE_SNAPSHOT:return False
    receipt,source,member=lineage
    if (row.get('receipt_only') is True)!=receipt or pack!=archive:return False
    if f.get('source_member') not in (None,member):return False
    # Library receipts are archive-bound, never canonical Git revision claims.
    if receipt:return hex_value(pack,HEX64)
    return row.get('source_commit')==source
def projected_member(row,f):
    # Called only after eligibility: fill known legacy member from exact trusted lineage.
    if f.get('storage')=='archive-preview':return dict(f,source_member=CAPTURED_LINEAGE[row['id']][2])
    return dict(f)
def eligible_rows(rows):
    return [dict(r,images=[projected_member(r,f) for f in r.get('images',[]) if eligible_member(r,f)]) for r in rows if isinstance(r,dict) and r.get('package_sha256') not in INELIGIBLE_PACKAGES]
def timestamp(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})',value):return None
    try:return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).isoformat()
    except ValueError:return None
def project_registry(raw):
    if not isinstance(raw,str) or len(raw.encode())>524288:raise ValueError('Registry budget')
    obj=json.loads(raw)
    rows=obj.get('entries') if isinstance(obj,dict) else None
    if not isinstance(rows,list) or len(rows)>150:raise ValueError('Registry shape')
    result=[];seen=set();total=0
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Entry shape')
        key=row.get('id')
        if not isinstance(key,str) or not ID.fullmatch(key) or key in seen:raise ValueError('Entry identity')
        seen.add(key)
        files=row.get('files',[])
        if not isinstance(files,list) or len(files)>300:raise ValueError('File shape')
        total+=len(files)
        if total>2000:raise ValueError('File budget')
        images=[]
        for i,f in enumerate(files):
            if not isinstance(f,dict):raise ValueError('File shape')
            path=f.get('path') or f.get('destination') or f.get('archiveMember')
            if not isinstance(path,str) or len(path)>300 or not re.search(EXTENSIONS,path,re.I):continue
            size=f.get('bytes');digest=f.get('sha256');blob=f.get('gitBlob');ref=f.get('ref')
            valid_hash=isinstance(digest,str) and HEX64.fullmatch(digest)
            valid_path=path.startswith('studio/') and all(p not in ('','.','..') for p in path.split('/')) and '\\' not in path
            published=(f.get('storage')=='published-repo' and type(size) is int and 0<size<=MAX_IMAGE and valid_hash and valid_path and isinstance(blob,str) and HEX40.fullmatch(blob) and isinstance(ref,str) and HEX40.fullmatch(ref))
            # Both historical spellings may be present; contradictory or malformed provenance is ineligible.
            archives=[f[k] for k in ('archive_sha256','archiveSha256') if k in f and f[k] is not None]
            if any(not hex_value(v,HEX64) or v in INELIGIBLE_PACKAGES for v in archives) or len(set(archives))>1:continue
            sources=[f[k] for k in ('source_sha256','sourceSha256') if k in f and f[k] is not None]
            if any(not hex_value(v,HEX64) or v in HELD_REVIEW_MEDIA for v in sources) or len(set(sources))>1:continue
            images.append(dict(index=i,name=path.split('/')[-1],media='audio' if re.search(r'\.(wav|ogg|flac|mp3)$',path,re.I) else 'image',storage='repo-image' if published else 'not-inline',bytes=size if type(size) is int else None,sha256=digest if valid_hash else None,blob=blob if published else None,ref=ref if published else None,archive_sha256=archives[0] if archives else None,source_sha256=sources[0] if sources else None))
        def field(k,n=1000):
            v=row.get(k);return v[:n] if isinstance(v,str) else ''
        pr=row.get('pullRequest');pack=row.get('package');lib=pack.get('path') if isinstance(pack,dict) else None
        result.append(dict(id=key,package_sha256=pack.get('sha256') if isinstance(pack,dict) and isinstance(pack.get('sha256'),str) and HEX64.fullmatch(pack['sha256']) else None,delivered_at=timestamp(row.get('delivered_at')),registered_at=timestamp(row.get('registered_at')),source_commit=field('sourceCommit',40),owner=field('owner',80),kind=field('kind',160),approval=field('approval'),storage=field('storage',100),next=field('next'),pr=pr if type(pr) is int and 0<pr<100000 else None,library=lib[:300] if isinstance(lib,str) and lib.startswith('/Overtime Restaurant/') else None,images=images))
    return eligible_rows(result)
def registry_at(fetch,sha):
    if not isinstance(sha,str) or not HEX40.fullmatch(sha):raise ValueError('Registry commit')
    return project_registry(fetch('https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/'+REGISTRY))
def merge_captured(rows,snapshot):
    """Only retain privately verified review copies while their exact source stays registered."""
    if not snapshot or snapshot.get('project')!=PROJECT:return rows
    old={r['id']:r for r in snapshot.get('assets',[]) if isinstance(r,dict) and 'id' in r}
    for row in rows:
        prev=old.get(row['id'])
        if not prev:continue
        # The stable registry ID preserves first-registration time even across source revisions.
        if not row.get('registered_at') and timestamp(prev.get('registered_at')):row['registered_at']=prev['registered_at']
        if not row.get('source_commit') or row['source_commit']!=prev.get('source_commit'):continue
        if not row.get('source_at') and timestamp(prev.get('source_at')):row['source_at']=prev['source_at']
        current_hashes={f.get('sha256') for f in row['images']}
        for f in prev.get('images',[]):
            if f.get('storage')!='archive-preview' or type(f.get('index')) is not int or not 900<=f['index']<=999:continue
            exact_package=bool(row.get('package_sha256') and row['package_sha256']==prev.get('package_sha256')==f.get('archive_sha256'))
            exact_member=f.get('source_sha256') in current_hashes and isinstance(f.get('source_sha256'),str) and HEX64.fullmatch(f['source_sha256'])
            if (exact_package or exact_member) and f.get('preview_commit')==snapshot.get('commit') and eligible_member(row,f) and not any(x['index']==f['index'] for x in row['images']):row['images'].append(projected_member(row,f))
    return rows
def captured_receipts(rows,snapshot):
    """Library receipts are captured review evidence, never canonical registration."""
    if not snapshot or snapshot.get('project')!=PROJECT:return []
    registered={r.get('package_sha256') for r in rows if r.get('package_sha256')}
    seen={r.get('id') for r in rows}
    result=[]
    for r in eligible_rows(snapshot.get('library_receipts',[])):
        key=r.get('id');pack=r.get('package_sha256')
        if not isinstance(key,str) or not ID.fullmatch(key) or key in seen or not isinstance(pack,str) or not HEX64.fullmatch(pack) or pack in registered or r.get('receipt_only') is not True:continue
        seen.add(key);registered.add(pack)
        # Do not expose any unverified canonical source claim on a Library-only receipt.
        clean=dict(r,images=[f for f in r['images'] if f.get('preview_commit')==snapshot.get('commit')]);clean.pop('source_commit',None);result.append(clean)
    return result
def verified_media(f,data):
    if not isinstance(data,bytes) or len(data)!=f['bytes'] or hashlib.sha256(data).hexdigest()!=f['sha256'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=f['blob']:raise ValueError('Media integrity')
    if data.startswith(b'\x89PNG\r\n\x1a\n'):mime='image/png';ext=('.png',)
    elif data.startswith(b'\xff\xd8\xff'):mime='image/jpeg';ext=('.jpg','.jpeg')
    elif data[:4]==b'RIFF' and data[8:12]==b'WEBP':mime='image/webp';ext=('.webp',)
    elif data[:4]==b'RIFF' and data[8:12]==b'WAVE':mime='audio/wav';ext=('.wav',)
    elif data.startswith(b'OggS'):mime='audio/ogg';ext=('.ogg',)
    elif data.startswith(b'fLaC'):mime='audio/flac';ext=('.flac',)
    elif data.startswith(b'ID3') or len(data)>2 and data[0]==255 and data[1]&224==224:mime='audio/mpeg';ext=('.mp3',)
    else:raise ValueError('Unsupported media type')
    if not f['name'].lower().endswith(ext):raise ValueError('Media extension mismatch')
    return mime,data
def preview(fetch,sha,key,index,*,snapshot=None,cache=CACHE):
    if snapshot and snapshot.get('project')==PROJECT and snapshot.get('commit')==sha and isinstance(snapshot.get('assets'),list):
        rows=eligible_rows(snapshot['assets']);rows=rows+captured_receipts(rows,snapshot)
    else:
        if not callable(fetch):raise ValueError('Private reader unavailable')
        rows=merge_captured(registry_at(fetch,sha),snapshot)
    matches=[f for r in eligible_rows(rows) if r['id']==key for f in r['images'] if f['index']==index and f['storage'] in ('repo-image','archive-preview') and (f['storage']!='archive-preview' or f.get('preview_commit')==sha)]
    if len(matches)!=1:raise ValueError('Media not eligible')
    f=matches[0]
    if not isinstance(f.get('blob'),str) or not HEX40.fullmatch(f['blob']) or not isinstance(f.get('sha256'),str) or not HEX64.fullmatch(f['sha256']) or type(f.get('bytes')) is not int or not 0<f['bytes']<=MAX_IMAGE:raise ValueError('Media metadata')
    candidate=cache/f['sha256']
    if candidate.is_file():
        with candidate.open('rb') as handle:data=handle.read(MAX_IMAGE+1)
        return verified_media(f,data)
    if f['storage']=='archive-preview' or not callable(fetch):raise ValueError('Private cached review copy unavailable')
    return verified_media(f,fetch('https://api.github.com/repos/'+PROJECT+'/git/blobs/'+f['blob']))
