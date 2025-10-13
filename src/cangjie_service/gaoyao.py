import jieba
from xiezhi_ml import XiezhiMl
from typing import Set


class Gaoyao:
    def __init__(self, xiezhi_ml_path: str):
        """
        Initialize Gaoyao with life insurance related keywords
        """
        # 强关键词：直接表示寿险的词汇
        self.strong_keywords: Set[str] = {
            "寿险", "人寿保险", "人寿险", "定期寿险", "终身寿险",
            "定寿", "终身寿", "增额终身寿", "定期人寿", "终身人寿",
            "身故保险金", "寿险产品", "人寿", "生存保险"
        }
        
        # 弱关键词：与寿险相关但不够明确的词汇
        self.weak_keywords: Set[str] = {
            "保额", "身故", "全残", "受益人", "保险金",
            "投保人", "被保险人", "保费", "缴费期", "保障期限",
            "现金价值", "保单", "理赔", "免责期"
        }
        
        # 排除词：排除其他保险类型
        self.exclude_keywords: Set[str] = {
            "医疗险", "重疾险", "意外险", "车险", "财产险",
            "健康险", "年金险", "教育金", "养老金"
        }

        self.xiezhi_ml = XiezhiMl(xiezhi_ml_path)
        

    def intent_detection(self, message: str) -> bool:
        is_life_insurance = self.intent_detection_by_rule(message) or self.intent_detection_by_xiezhi_ml(message)
        return is_life_insurance

    def intent_detection_by_xiezhi_ml(self, message: str) -> bool:
        prediction =self.xiezhi_ml.predict(message)
        if prediction["predicted_class_id"] == "1" and prediction["confidence"] >0.8:
            print(f"Xiezhi ML: {message} is life insurance and confidence is {prediction['confidence']}")
            return True
        return False

    def intent_detection_by_rule(self, message: str) -> bool:
        """
        Detect if the user is discussing life insurance by rule-based approach
        
        Args:
            message: User input message
            
        Returns:
            bool: True if the message is about life insurance, False otherwise
        """
        if not message or not message.strip():
            return False
        
        # 使用jieba分词
        words = set(jieba.cut(message.lower()))
        
        # 检查是否包含排除词，如果有则不是寿险
        if any(exclude_word in message for exclude_word in self.exclude_keywords):
            return False
        
        # 检查强关键词
        strong_match = bool(words & self.strong_keywords)
        if strong_match:
            return True
        
        # 检查弱关键词组合（至少2个弱关键词才算匹配）
        weak_match_count = len(words & self.weak_keywords)
        if weak_match_count >= 2:
            return True
        
        return False


if __name__ == "__main__":
    gaoyao = Gaoyao(r"D:/CodeSpaces/cangjie-ai/xiezhi/onnx_model")
    print(gaoyao.intent_detection("我想买一份寿险"))
    print(gaoyao.intent_detection("我想买一份重疾险"))
    print(gaoyao.intent_detection("我想买一份意外险"))
    print(gaoyao.intent_detection("被保险人去世后多久能赔？"))
