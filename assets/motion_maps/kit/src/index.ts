import { registerRoot } from "remotion";
import { PHONG } from "./kit/phong";

declare const require: (m: string) => typeof import("./Root");
// phông tải xong mới nạp khuôn (xem kit/phong.ts); "require" chứ không "import" để mọi phép đo chữ trong khuôn chạy sau bước chờ
PHONG.then(() => registerRoot(require("./Root").RemotionRoot));
