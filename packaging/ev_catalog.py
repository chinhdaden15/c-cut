"""Tạo danh mục style Cartoon (skill explainer-video) cho app từ trang gốc doorlessai/explainer-video (docs/styles-data.js + docs/cards).

  python packaging/ev_catalog.py [thư-mục-repo-gốc]     (mặc định ~/.cache/doorlessai/explainer-video)

Ghi assets/explainer/ccut/catalog.json (mục + style, tên / mô tả tiếng Việt) và assets/explainer/ccut/cards/<id>.webp
(ảnh động xem trước thu nhỏ 320×180). Chạy lại khi cập nhật bộ dựng từ bản gốc; style mới chưa có bản dịch dùng tên tiếng Anh.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "explainer" / "ccut"

STATIONS = {   # id → (tên mục tiếng Việt, mô tả ngắn)
    "01-product-launch": ("Ra mắt sản phẩm", "Giới thiệu app, phần mềm, thiết bị"),
    "02-viral-shorts": ("Short viral & móc câu", "Video ngắn giữ chân, đếm ngược, câu đố"),
    "03-ai-tech": ("AI & công nghệ", "Quy trình AI, so sánh công cụ, kiến trúc hệ thống"),
    "04-documentary": ("Điều tra & vụ án", "Hồ sơ bí ẩn, vụ án, lừa đảo, tai nạn"),
    "05-finance-maps": ("Kinh tế, tiền & bản đồ", "Tài chính, địa chính trị, lịch sử chiến tranh"),
    "06-science-3d": ("Khoa học & 3D", "Cách mọi thứ vận hành, cắt lớp 3D, vũ trụ, y học"),
    "07-courses-books": ("Tư duy & sách", "Tâm lý, thói quen, tóm tắt sách, lịch sử que"),
    "08-creative-brand": ("Điện ảnh & thiết kế", "Tuyên ngôn thương hiệu, kiểu chữ, thể thao"),
}

VI = {   # id → (tên, mô tả)
    "macbook-3d-showcase": ("Mở màn laptop 3D", "Laptop mở nắp trên bàn xoay sứ, màn hình xanh đưa máy quay vào màn ra mắt."),
    "saas-spatial-tour": ("Tour giao diện kính mờ", "Không gian làm việc kính mờ nghiêng phối cảnh, con trỏ diễn hoạt, số liệu chạy."),
    "iphone-spatial-reel": ("Phòng chụp điện thoại 3D", "Điện thoại 3D trên phông ấm, sóng âm sống động và thẻ vuốt."),
    "spatial-command-k": ("Thanh tìm kiếm Command-K", "Nền cực quang sau thanh tìm kiếm kính mờ, gõ phím và xung triển khai."),
    "github-3d-skyline": ("Thành phố commit 3D", "Thành phố isometric gồm các tháp đóng góp xanh ngọc, máy quay bay thấp."),
    "bento-keynote": ("Lưới Bento kiểu keynote", "Bố cục Bento ánh ngày, máy quay lao vào từng ô thông số."),
    "product-hunt-teaser": ("Clip ngày ra mắt", "Trước – sau, lật thẻ sản phẩm 3D, lời nhà sáng lập và cột mốc ra mắt."),
    "before-after-ux-slider": ("Trước – sau trượt ngang", "Tia laser gạt đi nút thừa, giữ lại một trang thanh toán gọn."),
    "pricing-tier-magnet": ("Bảng giá & gói Pro", "Ba gói kính xoay quanh công tắc thanh toán, gói Pro thành doanh thu."),
    "founder-mrr-milestone": ("Cột mốc doanh thu", "Theo thuê bao đầu tiên qua sổ sách xanh ngọc tới doanh thu 5 chữ số."),
    "kinetic-stomp-drums": ("Chữ dậm theo nhịp trống", "Đảo màu toàn khung, chữ đập theo nhịp — cho teaser dồn dập."),
    "social-thread-viral": ("Mổ xẻ thread & tin nhắn", "Chuỗi bài mạng xã hội nghiêng 3D, trích tin nhắn và zoom tô sáng."),
    "year-wrapped-recap": ("Tổng kết năm", "Dải hình học chuyển động, đồng hồ số cột mốc, bảng xếp hạng nổi bật."),
    "satire-punch-explainer": ("Giải thích châm biếm", "Người que tự mãn đổi một chi tiết nhỏ, chữ viết tay và domino đổ dây chuyền."),
    "quiz-countdown-hook": ("Câu đố 5 giây", "Gấp ba lần, đục một lỗ — năm giây để đoán kết quả."),
    "receipt-expose-scroll": ("Hoá đơn dài từng dòng", "Máy tính tiền in từng khoản chi tới tổng cuối cùng."),
    "day30-challenge-tracker": ("Bảng thử thách 30 ngày", "Nhật ký đóng dấu mỗi đơn bán và mỗi ngày im ắng."),
    "quote-highlighter-reel": ("Tô sáng trích dẫn sách", "Cuốn sách bìa vải mở ra thành câu trích hai màu."),
    "viral-retention-hook": ("Móc câu 3 giây đầu", "Giọt nước nhảy ngược vào ống nhỏ giọt — câu hỏi giữ người xem."),
    "casually-minimal-doodle": ("Người que vẽ tay tối giản", "Nét bút xiêu vẹo, ánh nhìn kéo dài khó xử và biểu đồ tung cú chốt."),
    "infographics-flat-motion": ("Infographic phẳng màu đậm", "Câu chuyện kinh tế kể bằng nhân vật phẳng từ ngân hàng ra chợ, lớp học."),
    "agent-swarm-orch": ("Sơ đồ nhiều agent AI", "Bộ điều phối chia việc cho sáu ô làm việc, tự kiểm và sửa lỗi."),
    "cinema-code-diff": ("Sửa code & biểu đồ lửa", "Trình soạn thảo tối, tái cấu trúc code và biểu đồ độ trễ thu nhỏ dần."),
    "cli-terminal-launch": ("Dòng lệnh kính mờ", "Terminal trong suốt trên nền cực quang, một dòng lệnh và cửa sổ xem trước."),
    "llm-transformer-3d": ("Ma trận mạng nơ-ron 3D", "Theo bốn token qua chồng ma trận để thấy ngữ cảnh chọn chữ tiếp theo."),
    "system-arch-iso": ("Sơ đồ hệ thống isometric", "Theo một yêu cầu qua cụm máy chủ, bộ nhớ đệm và cơ sở dữ liệu."),
    "algorithm-manim-canvas": ("Minh hoạ thuật toán", "Hai mặt tìm kiếm gặp nhau trên dòng mực tím, vẽ ra đường ngắn nhất."),
    "intuitive-3d-physics": ("Vật lý 3D trực quan", "Mũi tên đỏ chạy quanh mạch vàng, nhìn vào bên trong bóng bán dẫn."),
    "kinetic-data-poster": ("Poster số liệu động", "Từng biểu đồ minh hoạ nối tiếp kể chặng đường sản phẩm."),
    "stat-chart-race": ("Đua biểu đồ cột", "Mười cột màu tranh hạng qua nhiều thời kỳ."),
    "ai-risk-creature-fable": ("Ngụ ngôn thí nghiệm tư duy", "Chú bảo vệ một mắt được thưởng huy chương vì nhốt chính lũ thỏ nó phải bảo vệ."),
    "ai-automation-pipeline": ("Dây chuyền tự động hoá", "Bi đá qua ba cổng đồng và lăng kính, dòng vàng làm quay bánh đà."),
    "old-vs-new-workflow": ("Cách cũ vs AI", "Một việc: timeline rối rắm bên này, một lệnh bên kia."),
    "prompt-to-profit-loop": ("Bánh đà nội dung đa kênh", "Một ý tưởng biến thành năm dạng nội dung và nuôi số tiếp theo."),
    "side-hustle-scoreboard": ("Bảng xếp hạng lợi nhuận", "Đặt năm mô hình kiếm tiền lên cùng bảng điểm 90 ngày."),
    "api-cost-showdown": ("Mổ xẻ chi phí phần mềm", "Tách hoá đơn phần mềm hằng tháng thành bốn khoản có thể thay."),
    "local-vs-cloud-stack": ("AI trên mây vs trên máy", "Theo một câu lệnh từ cổng mây nghẽn vào GPU riêng được che chắn."),
    "tool-stack-blueprint": ("Các tầng công cụ", "Tách dây chuyền một người thành bốn tấm kính, theo một ý tưởng xuyên qua."),
    "branch-hardware-3d": ("Cắt lớp vi mạch 3D", "Theo bộ xử lý từ mạch nguồn xuống tận một kênh dẫn."),
    "coldfusion-empire": ("Phim tài liệu đế chế công nghệ", "Tông tối, kể lịch sử một công nghệ từ khởi đầu tới trung tâm dữ liệu."),
    "vox-halftone": ("Bản đồ báo chí chấm in", "Bản đồ nổi và hiệu ứng chấm in kiểu báo, từ quỹ đạo xuống đường phố."),
    "magnates-corkboard": ("Bảng bằng chứng điều tra", "Sợi chỉ đỏ nối hộp thư, giao dịch nửa đêm dưới ánh đèn vàng."),
    "split-timeline-heist": ("Hai dòng thời gian song song", "Một đồng hồ, hai nhân vật — tới khi đường đi gặp nhau."),
    "sunnyv2-rise-fall": ("Thăng trầm nhà sáng tạo", "Bốn năm gây dựng khán giả, ba phút mất hàng triệu người theo dõi."),
    "aviation-blackbox-radar": ("Radar & hộp đen máy bay", "Radar mất dấu chuyến bay, hộp đen ghi thêm 36 giây."),
    "fern-3d-crime-room": ("Hiện trường 3D isometric", "Cửa thép mở, đi bảy giây qua căn hầm rồi đọc lộ trình trên sơ đồ sàn."),
    "ponzi-pyramid-collapse": ("Kim tự tháp Ponzi sụp đổ", "Theo 100 đô lên kim tự tháp kính và thấy đáy nứt khi dòng tiền dừng."),
    "dayone-docu-essay": ("Tiểu luận mực đen – đỏ", "Bóng đen mời thêm một phút, đồng hồ đầu giường giữ hoá đơn."),
    "aviation-design-chronicle": ("Cắt lớp máy bay điện ảnh", "Bay quanh máy bay, bóc lớp vỏ bạc, theo lộ trình đã định hình đôi cánh."),
    "kento-bento-blueprint": ("Bản vẽ phi vụ cắt giấy", "Sợi dây đứt, ba nghi phạm, hai tấm ảnh truy dấu chiếc mặt nạ."),
    "lemmino-noir-dossier": ("Hồ sơ bí ẩn tối giản", "Chân dung mực, một điểm đỏ và hai nhân chứng cách nhau 75 phút."),
    "epichistory-3d-campaign": ("Chiến dịch lịch sử 3D", "Chỉ huy ra hiệu giữa cơn bão, hải đồ vẽ tay theo hạm đội qua eo biển."),
    "macmave-3d-mystery": ("Bí ẩn đêm 3D", "Trực thăng tìm kiếm lượn trên hồ núi, một đốm sáng đứng yên trên mặt nước."),
    "3d-globe-network": ("Mạng lưới cáp & vệ tinh 3D", "Theo tín hiệu vượt đại dương trong cáp quang và lên quỹ đạo thấp."),
    "geopolitics-chokepoint": ("Địa chính trị & eo biển", "Từ quả địa cầu giấy xuống mặt tàu chở dầu, đo eo biển, theo dòng dầu."),
    "wealth-compounding": ("Tài chính & lãi kép", "Tờ tiền rách mở ra két đồng, theo một khoản gửi qua bốn thập kỷ."),
    "macro-cycle-clock": ("Bánh răng kinh tế vĩ mô", "Lãi suất đổi truyền qua tín dụng, chi tiêu, lạm phát và giá tài sản."),
    "rich-vs-broke-cashflow": ("Hai ngả dòng tiền", "Một tháng lương chia hai: trả góp xe và cổ phiếu sinh cổ tức."),
    "inflation-basket-shrink": ("Lạm phát & co gói hàng", "Theo 100 đô qua quầy siêu thị, cân gói hàng nhẹ dần."),
    "spotlight-map-flyover": ("Bản đồ địa hình tối rọi đèn", "Đèn rọi theo một container vàng từ cảng này sang cảng khác."),
    "empire-territory-timelapse": ("Bản đồ chiếm lĩnh thị trường", "Từ một kho nhỏ lan ra khắp các đầu mối trên bản đồ."),
    "battle-map-tactics": ("Bản đồ chiến thuật trận đánh", "Từng hàng quân biến mất trong thế gọng kìm trên bản đồ giấy da nổi."),
    "billion-dark-cinema": ("Tiểu luận giàu có tối giản", "Quân tốt vàng tiến lên, cát rơi, cầu thang mọc ra từ đá đen."),
    "metro-line-growth": ("Tuyến metro mọc dần", "Theo tuyến đường sắt qua sông ra ngoại ô, từng ga một."),
    "ops-room-track": ("Radar hải quân chiến thuật", "Theo hạm đội và phi đội dọc bờ biển dưới trăng, từng mốc thời gian."),
    "military-toe-cards": ("Thẻ biên chế quân đội", "Từ một ô trống trên thẻ đơn vị tới danh sách trang bị trung đội."),
    "siege-fortress-diagram": ("Sơ đồ vây thành", "Bản đồ khắc nghiêng thành địa hình nổi, năm tháng trôi dọc bờ biển."),
    "naval-convoy-chart": ("Hải đồ đoàn tàu", "Từ góc nhìn trên không xuống nét chì trên hải đồ thời chiến."),
    "polity-year-morph": ("Bản đồ chính trị theo năm", "Biên giới dịch chuyển từng năm, từ cả châu lục tới một eo biển."),
    "empire-rank-timeline": ("Xếp hạng các đế chế", "Năm đế chế trên bản đồ, xếp hạng theo lãnh thổ lớn nhất."),
    "border-microcartography": ("Biên giới cận cảnh", "Ghim từ bản đồ thế giới lao vào từng khúc quanh của một đường biên."),
    "geo-puzzle-diagram": ("Câu đố địa lý", "Tìm điểm khác giữa hai bản đồ, theo con thuyền và hạt phù sa tới đáp án."),
    "nation-animated-chronicle": ("Biên niên quốc gia hoạt hình", "Các quan chức với tay qua bàn, dưới tay họ một đất nước biến mất."),
    "rise-fall-map-essay": ("Nhân vật phẳng & bản đồ lịch sử", "Hai sứ giả chốt giá, lá cờ hạ xuống, vùng đất đổi màu."),
    "ancient-civ-mapboard": ("Bản đồ nền văn minh cổ", "Chân dung mực nhường chỗ cho tập bản đồ da: vượt biển, thành ven biển, gốm."),
    "token-senate-diagram": ("Sơ đồ ghế nghị viện", "Theo một ô vuông qua nghị trường, phiếu hoà mở đường cho ba con tàu."),
    "flotilla-track-diagram": ("Vệt hành trình hạm đội", "Hai vệt trắng trên biển đêm, thứ tự sự kiện đảo ngược."),
    "finance-diorama-3d": ("Sa bàn lịch sử tài chính", "Theo tờ biên lai ngân hàng từ thương vụ đêm trăng tới phòng họp đối chất."),
    "polymatter-vector-econ": ("Kinh tế vector màu pastel", "Theo một gói hàng từ kho tới cửa nhà, tách riêng phần phụ phí."),
    "realdata-3d-columns": ("So sánh độ cao 3D", "Đi dọc hàng tượng, đọc chiều cao trên các tháp cắm cờ xuyên mây."),
    "bazbattles-war-parchment": ("Bản đồ chiến tranh huy hiệu", "Chân dung ngà và cờ mạ vàng theo hai đạo quân trên bản đồ nổi đỏ thẫm."),
    "eastory-frontline-map": ("Bản đồ chiến tuyến động", "Mặt trận đổi từng ngày, từ tập bản đồ châu lục tới quân cờ trên bản đồ nổi."),
    "geohistory-map-chronicle": ("Bản đồ phẳng & biên giới", "Theo đường biên giữa hai vùng cho tới khi nó biến mất khỏi bản đồ."),
    "oversimplified-history-stage": ("Lịch sử nhân vật chibi & bản đồ", "Hai đạo quân băng châu Âu vì một củ cà rốt — một chú ngựa phân xử."),
    "blackhole-glsl": ("Hố đen tương đối tính", "Rơi về phía hố đen, theo ánh sáng từ phía bên kia đĩa bồi tụ."),
    "exploded-3d": ("Cắt lớp máy tính AI 3D", "Theo dòng làm mát qua lá đồng, nhấc tản nhiệt lên thấy bộ nhớ và chip."),
    "kurzgesagt-cosmos": ("Khoa học vector phẳng", "Chuyến thám hiểm bên biển theo tia sáng trắng qua tinh thể thành bầu trời màu."),
    "bio-cellular-micro": ("Giải phẫu & tế bào", "Từ bề mặt cơ quan bóng loáng xuống tế bào và ống dẫn bên dưới."),
    "wealth-scale-skyscraper": ("So sánh quy mô cả thành phố", "Đứng cạnh khối tiền một triệu đô, rồi nghìn khối như thế mọc cao hơn phố."),
    "dopamine-brain-spike": ("Sơ đồ thần kinh y học", "Theo dopamine qua khe synapse, so một cú tăng vọt với một đường tăng dần."),
    "clean-vector-explainer": ("Giải thích vector gọn", "Người tí hon đẩy công tắc khổng lồ, tín hiệu màu vẽ thói quen thành hình."),
    "motorsport-crash-replay": ("Tua lại va chạm đua xe", "Theo luồng gió vào khúc cua, dừng hình đúng lúc hai bánh chạm nhau."),
    "heritage-architecture-walk": ("Dạo kiến trúc di sản", "Từ mái ngói xuống quảng trường cổ, đi dưới vòm đá, mái dựng lại từng kèo."),
    "amerra-medical-3d": ("Cắt lớp mô y khoa 3D", "Theo làn sương qua khoang mũi trong suốt tới bề mặt niêm mạc."),
    "ancient-athens-3d": ("Dựng lại đền cổ 3D", "Bay qua mái đá, ngước nhìn trán tường sơn màu, băng qua sảnh ra ánh ngày."),
    "astrum-space-odyssey": ("Bay ngang hành tinh", "Theo tàu thăm dò qua dải mây Sao Mộc, vành đai Sao Thổ ra không gian liên sao."),
    "cellular-bio-3d": ("Sinh học vi mô phát sáng", "Từ mao mạch qua tế bào trong suốt tới cỗ máy quay của ty thể."),
    "crash-physics-3d": ("Quỹ đạo & va chạm xe 3D", "Theo chiếc xe vàng vào hầm, tua lại cú chạm làm mũi xe xoay."),
    "evolution-agent-blobs": ("Sinh vật mô phỏng tiến hoá", "Hai sinh vật tranh bữa trưa, theo cái giá của cuộc chiến qua 50 thế hệ."),
    "hoog-3d-monolith": ("Công trình dân dụng 3D", "Tàu hàng tới gần cầu thấp, bốn đối trọng hạ xuống, mặt đường nâng lên."),
    "lesics-engineering-3d": ("Cắt lớp cơ điện 3D", "Tách rời động cơ, theo dòng điện từ cuộn đồng tới cánh quạt quay."),
    "science-scale-journeys": ("Hàng không & quy mô vũ trụ", "Theo máy bay nghiên cứu trên mây, rồi lùi ra tới vũ trụ quan sát được."),
    "pharma-moa-whiteboard": ("Bảng trắng cơ chế thuốc", "Bút dạ vẽ từ mặt cắt dạ dày tới thụ thể nơi thuốc tác động."),
    "machine-cutaway-3d": ("Cắt lớp máy móc 3D", "Từ toàn bộ cỗ máy vào mặt cắt đang vận hành rồi lùi ra."),
    "engineering-force-diagram": ("Sơ đồ lực kỹ thuật", "Dòng chảy qua ống thắt, mặt cắt, lực áp suất và phương trình."),
    "civic-infra-exploded": ("Hạ tầng đô thị bóc lớp", "Nhấc mặt đường, bóc cáp ngầm, theo tia sáng vượt đại dương."),
    "structural-load-sketch": ("Phác thảo tải trọng kết cấu", "Mũi tên lực, biểu đồ uốn và mặt cắt bê tông xoay."),
    "industrial-flow-cutaway": ("Cắt lớp dây chuyền công nghiệp", "Theo dòng chảy qua nhà máy từ ống cấp tới cốc thành phẩm."),
    "nautical-diagram-cutaway": ("Cắt lớp kỹ thuật tàu thuỷ", "Từ trên cao xuống mặt nước, xem phao nhỏ giữ con tàu khỏi lật."),
    "anatomy-orbit-tutorial": ("Xoay quanh giải phẫu 3D", "Xoay quanh khớp vai, theo từng bó cơ vàng từ xương bả vai tới cánh tay."),
    "organ-physiology-anim": ("Giải phẫu & dòng máu", "Theo hồng cầu trong mạch, tách thành phần máu, van tĩnh mạch đóng lại."),
    "clinical-procedure-3d": ("Thủ thuật y khoa 3D", "Cận cảnh từng bước thủ thuật với dòng thời gian bốn giai đoạn."),
    "cosmos-ambient-odyssey": ("Du hành vũ trụ êm đềm", "Trôi qua thiên hà xoắn ốc, quanh khoảng trống tới chân trời vũ trụ."),
    "speculative-ship-systems": ("Hệ thống tàu vũ trụ giả tưởng", "Bay quanh tàu, bóc lớp giáp, theo xung năng lượng từ lõi tới ống xả."),
    "canon-ship-turntable": ("Bàn xoay tàu điện ảnh", "Xoay quanh tàu kéo cũ, chui dưới thân tàu, đo khe hở quyết định thiết kế."),
    "globaldata-3d-scale": ("Sàn so sánh quy mô 3D", "Hàng thiên thể điêu khắc, đường kính treo lơ lửng trên sàn studio tối."),
    "nasa-cosmos-sim": ("Mô phỏng không gian khoa học", "Theo ánh sáng từ đài quan sát tới hình ảnh cong của đĩa hố đen."),
    "domino-chain-3d": ("Domino cấp số nhân", "Viên bi đẩy domino 5 cm, viên thứ 30 cao 101 mét giữa công viên."),
    "pareto-80-20-lever": ("Đòn bẩy 80/20 tối giản", "Bốn quả tạ sắt, một quả cầu vàng — phần nhỏ việc tạo phần lớn kết quả."),
    "desktop-stickman-studio": ("Người que trên màn hình", "Người que cướp công cụ chọn vùng và lật thế con trỏ hống hách."),
    "mindset-minimal-ink": ("Tiểu luận tư duy nét mực", "Người đọc lạc dòng, chiếc chuông đỏ nhỏ chỉ cách quay lại."),
    "stick-qa-history": ("Lịch sử hỏi đáp người que", "Người que hỏi đáp kể lịch sử trên bản đồ, ngắn gọn dí dỏm."),
    "illustrated-civilization-story": ("Lịch sử vẽ phấn bảng đen", "Cái nhướng mày, dấu ấn đất sét và câu hỏi nền văn minh cổ để lại."),
    "domain-knowledge-poster": ("Poster bản đồ kiến thức", "Quả táo rơi, lưới cong, photon — cả một môn học trên bản đồ viết tay."),
    "cgpgrey-stick-logic": ("Logic người que đơn sắc", "Chín cướp biển, ba ứng viên và một chiếc mũ rất quan trọng."),
    "schooloflife-vintage-collage": ("Tiểu luận cắt dán giấy cổ", "Sáu chân dung giấy, hai người lặng lẽ và đĩa nhạc cứ nhảy rãnh."),
    "quantum-fluid-shader": ("Trường sóng óng ánh", "Chất lỏng cuộn xoáy rồi hoà thành giao thoa sóng đều."),
    "swiss-kinetic": ("Kiểu chữ lưới Thụy Sĩ", "Lưới mô-đun lộ rõ, khối cam quốc tế, dải chữ trượt ngược chiều."),
    "cyberpunk-glitch": ("HUD công nghiệp nhiễu sóng", "Khung vàng – than tương phản cao, chữ vát góc, bảng đo, cắt RGB."),
    "liquid-glass-manifesto": ("Tuyên ngôn kính lỏng & chữ serif", "Ba thấu kính xoay đưa cặp cầu đỏ – lam vào và ra tiêu điểm."),
    "teded-editorial-cutout": ("Hoạt hình cắt giấy truyện tranh", "Làn gió biến sợi bồ công anh thành chiếc dù của lữ khách tí hon."),
    "sports-telestrator": ("Bảng chiến thuật thể thao 3D", "Cầu thủ chạy cánh kéo hậu vệ, dừng hình, vẽ đường chuyền và diễn tiếp."),
}

BENCH = ("youtube", "YouTube Benchmark", "Style học theo kênh YouTube nổi tiếng (chỉ học cách dựng)")
FLAG = ("flagship", "3D nổi bật", "Thế giới 3D có bóng đổ thật, kính khúc xạ")


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".cache" / "doorlessai" / "explainer-video").expanduser()
    js = (src / "docs" / "styles-data.js").read_text(encoding="utf-8")
    data = json.loads(js[js.index("{"): js.rindex("}") + 1])
    have = {p.name for p in (ROOT / "assets" / "explainer" / "styles").iterdir() if (p / "demo" / "index.html").exists()}
    styles, miss = [], []
    for s in data["styles"]:
        if s["id"] not in have:
            continue
        t, g = VI.get(s["id"], (s["titleEn"], s["taglineEn"]))
        if s["id"] not in VI:
            miss.append(s["id"])
        b = s.get("benchmarkChannel") or {}
        styles.append({"id": s["id"], "station": s["station"], "title": t, "tagline": g, "title_en": s["titleEn"],
                       "best_for": s.get("bestForEn") or [], "palette": s.get("palette") or [], "bgm": s.get("bgm") or "none",
                       "duration": s.get("duration"), "supports": s.get("supports") or ["16:9", "9:16"],
                       "featured": bool(s.get("featured")), "featured_rank": s.get("featuredRank") or 99,
                       "benchmark": ({"name": b.get("name"), "url": b.get("url"), "subs": b.get("subscribersDisplay")} if b else None)})
    stations = [{"id": k, "title": v[0], "sub": v[1], "count": sum(1 for s in styles if s["station"] == k)} for k, v in STATIONS.items()]
    extra = [{"id": BENCH[0], "title": BENCH[1], "sub": BENCH[2], "count": sum(1 for s in styles if s["benchmark"])},
             {"id": FLAG[0], "title": FLAG[1], "sub": FLAG[2], "count": sum(1 for s in styles if s["featured"])}]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "catalog.json").write_text(json.dumps({"source": "github.com/doorlessai/explainer-video (MIT)", "groups": extra + stations,
                                                 "styles": styles}, ensure_ascii=False, indent=1), encoding="utf-8")
    # ảnh động xem trước 320×180 (bỏ nửa số khung, webp q55) — cả bộ ~11 MB
    from PIL import Image, ImageSequence
    cd = OUT / "cards"; cd.mkdir(exist_ok=True)
    for s in styles:
        f, o = src / "docs" / "cards" / f"{s['id']}.webp", cd / f"{s['id']}.webp"
        if not f.exists() or (o.exists() and o.stat().st_mtime > f.stat().st_mtime):
            continue
        im = Image.open(f)
        fr = [x.convert("RGB").resize((320, 180), Image.LANCZOS) for x in ImageSequence.Iterator(im)]
        fr[0].save(o, save_all=True, append_images=fr[1::2][1:], duration=im.info.get("duration", 80) * 2, loop=0, quality=55, method=6)
    print(f"{len(styles)} style · {len(stations)} mục · chưa dịch: {miss or 'không'}")


if __name__ == "__main__":
    main()
