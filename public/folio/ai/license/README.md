# Folio 本地模型

你输入的文字与截图在浏览器的临时工作线程里处理。网页只从本站按需读取下列固定文件。首次使用文字匹配约需 19 MB，截图识别需再载入约 6 MB。本地版附带模型，可离线使用。关闭页面或选择「清除本次输入」会丢弃输入，浏览器可能继续缓存模型文件。

账号搭配使用文字识别和语义检索。样片由库内预设、示意图和虚构数据合成，导出时不包含账号截图、简介或识别文字。请自行核对识别结果，使用真实素材替换示例。

「人后字幕」可选择口播截图试排。透明人像直接参与合成，普通截图在浏览器内估算人物蒙版。首次用普通截图时约需载入 3.3 MB，已用过账号搭配时只需另载入约 260 KB。关掉编辑窗口或移除照片即可清除试排图。试排图不写入工程、参数或透明字层，选择「下载合成样片」会把当前人像放进 MP4。

## 组件与来源

- 人物分离使用 [MediaPipe Selfie Segmentation 的 ONNX Community 转换版](https://huggingface.co/onnx-community/mediapipe_selfie_segmentation/tree/be49485c8e027524be38591817fc5cd31bd9d00e)，portrait 来自 onnx/model.onnx。见 [Apache 2.0 许可](ocr-license.md)。

- 文字匹配使用 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5) 的 [Xenova 量化 ONNX 版本](https://huggingface.co/Xenova/bge-small-zh-v1.5/tree/75c43b069aac4d136ba6bc1122f995fedcfd2781)。semantic 来自 onnx/model_quantized.onnx，vocab 按 tokenizer.json 里的词表序号排列。见 [MIT 许可](bge-license.md)。
- 截图识别使用 [RapidOCR](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md) 分发的 PP-OCRv6 Tiny [检测](https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/det/PP-OCRv6_det_tiny.onnx) 和 [识别模型](https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/rec/PP-OCRv6_rec_tiny.onnx)。characters 提取自识别模型内嵌字典。模型由 PaddleOCR 项目提供，见 [Apache 2.0 许可](ocr-license.md)。
- 运行环境为 [Microsoft ONNX Runtime Web 1.24.3](https://www.npmjs.com/package/onnxruntime-web/v/1.24.3)，分别取自 ort.wasm.min.js、ort-wasm-simd-threaded.mjs 和 ort-wasm-simd-threaded.wasm。见 [MIT 许可](ort-license.md) 和[第三方声明](ort-notices.md)。

分发文件经 gzip 压缩，本地离线版另用 Base64 封装以适配本地文件访问。Folio 自行实现分词、截图处理、文字解码、检索和样片编排。
