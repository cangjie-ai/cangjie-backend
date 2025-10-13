import onnxruntime as ort
from transformers import AutoTokenizer
import numpy as np
import time
from typing import Dict, Any
from pathlib import Path
import os

class XiezhiMl:
    """
    一个封装了ONNX模型和分词器的、生产级的意图分类器。
    这个类的实例应该在服务启动时创建一次，并在所有请求之间共享。
    """
    def __init__(self, model_path):
        """
        构造函数：执行一次性的、昂贵的模型加载操作。
        :param model_path: 包含model.onnx和分词器文件的目录路径（本地路径）。
        """
        # 转换为绝对路径
        model_path_obj = Path(model_path).resolve()
        
        # 验证路径存在
        if not model_path_obj.exists():
            raise FileNotFoundError(f"模型路径不存在: {model_path_obj}")
        
        # 验证必需文件存在
        onnx_model_path = model_path_obj / "model.onnx"
        if not onnx_model_path.exists():
            raise FileNotFoundError(f"ONNX模型文件不存在: {onnx_model_path}")
        
        print(f"[{time.ctime()}] 开始从本地加载模型，路径: {model_path_obj} ...")
        start_time = time.time()
        
        # 1. 加载分词器（明确指定仅从本地加载，不从HuggingFace Hub下载）
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(model_path_obj),
            local_files_only=True  # 强制只使用本地文件，不联网下载
        )
        
        # 2. 加载ONNX模型（智能选择 CPU/GPU）
        # 获取可用的 providers
        available_providers = ort.get_available_providers()
        
        # 优先尝试 GPU，如果不可用则使用 CPU
        if 'CUDAExecutionProvider' in available_providers:
            providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
            print("  → 使用 GPU 加速（CUDA）")
        else:
            providers = ['CPUExecutionProvider']
            print("  → 使用 CPU 推理")
        
        # 抑制 CUDA 相关的错误日志
        session_options = ort.SessionOptions()
        session_options.log_severity_level = 3  # 只显示致命错误
        
        self.session = ort.InferenceSession(
            str(onnx_model_path),
            providers=providers,
            sess_options=session_options
        )
        
        end_time = time.time()
        print(f"[{time.ctime()}] 模型加载完毕。耗时: {end_time - start_time:.2f} 秒。")

    def predict(self, text: str) -> Dict[str, Any]:
        """
        执行快速的、轻量级的预测操作。
        这个方法可以被高并发地调用。
        :param text: 需要预测的输入文本。
        :return: 包含预测结果的字典。
        """
        # 1. 分词 (非常快)
        inputs = self.tokenizer(text, padding="max_length", truncation=True,
                                max_length=128, return_tensors="np")
        
        # 2. 准备输入 (非常快)
        onnx_inputs = {
            "input_ids": inputs["input_ids"].astype(np.int64),
            "attention_mask": inputs["attention_mask"].astype(np.int64),
            "token_type_ids": inputs["token_type_ids"].astype(np.int64)
        }
        
        # 3. 推理 (核心计算，在GPU上几十毫秒)
        outputs = self.session.run(None, onnx_inputs)
        logits = outputs[0]
        
        # 4. 后处理 (非常快)
        probabilities = self._softmax(logits)[0]
        predicted_class_id = np.argmax(probabilities).item()
        confidence = probabilities[predicted_class_id].item()
        
        return {
            "predicted_class_id": predicted_class_id,
            "confidence": confidence,
            "all_probabilities": probabilities.tolist()
        }

    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """计算softmax的辅助函数"""
        e_x = np.exp(x - np.max(x, axis=1, keepdims=True))
        return e_x / e_x.sum(axis=1, keepdims=True)

if __name__ == "__main__":

    xiezhi_ml = XiezhiMl(r"D:/CodeSpaces/cangjie-ai/xiezhi/onnx_model")
    print(xiezhi_ml.predict("我想买保险"))