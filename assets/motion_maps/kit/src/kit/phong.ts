import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const FONT = "Be Vietnam Pro";
export const DISPLAY = "Anton";
export const SERIF = "Playfair Display";
/** xong khi MỌI phông đã sẵn sàng. src/index.ts chờ cái này rồi mới nạp khuôn: đo bề rộng chữ lúc phông chưa tới thì ra số sai,
 *  mà số đo được nhớ lại suốt trang → cùng một thẻ khung này rộng khung kia hẹp (máy chậm hay bị) */
export const PHONG = Promise.all([
  loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-Medium.ttf"), weight: "500" }),
  loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-Bold.ttf"), weight: "700" }),
  loadFont({ family: FONT, url: staticFile("fonts/BeVietnamPro-ExtraBold.ttf"), weight: "800" }),
  loadFont({ family: DISPLAY, url: staticFile("fonts/Anton-Regular.ttf"), weight: "400" }),
  loadFont({ family: SERIF, url: staticFile("fonts/PlayfairDisplay-Italic-VF.ttf"), weight: "400 900", style: "italic" }),
]);
