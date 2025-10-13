"""
ONNX 推理性能测试脚本
比较 CPU vs GPU 的推理速度
"""
import time
from src.cangjie_service.xiezhi_ml import XiezhiMl
import numpy as np

def benchmark(model_path, test_queries, num_runs=100):
    """
    性能基准测试
    """
    print(f"{'='*60}")
    print(f"加载模型...")
    xiezhi = XiezhiMl(model_path)
    print(f"{'='*60}\n")
    
    # 预热（第一次运行通常较慢）
    print("预热中...")
    for query in test_queries[:5]:
        xiezhi.predict(query)
    
    # 单次推理测试
    print(f"\n{'='*60}")
    print("单次推理性能测试")
    print(f"{'='*60}")
    
    times = []
    for _ in range(num_runs):
        query = np.random.choice(test_queries)
        start = time.perf_counter()
        result = xiezhi.predict(query)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # 转换为毫秒
    
    print(f"测试次数: {num_runs}")
    print(f"平均耗时: {np.mean(times):.2f} ms")
    print(f"中位数:   {np.median(times):.2f} ms")
    print(f"最快:     {np.min(times):.2f} ms")
    print(f"最慢:     {np.max(times):.2f} ms")
    print(f"标准差:   {np.std(times):.2f} ms")
    
    # 批量推理测试（模拟并发）
    print(f"\n{'='*60}")
    print("批量推理测试（连续100次）")
    print(f"{'='*60}")
    
    start = time.perf_counter()
    for query in test_queries:
        xiezhi.predict(query)
    end = time.perf_counter()
    
    total_time = (end - start) * 1000
    avg_time = total_time / len(test_queries)
    qps = len(test_queries) / (end - start)
    
    print(f"总耗时:   {total_time:.2f} ms")
    print(f"平均耗时: {avg_time:.2f} ms")
    print(f"QPS:      {qps:.2f} 次/秒")
    
    # 显示一个预测示例
    print(f"\n{'='*60}")
    print("预测示例")
    print(f"{'='*60}")
    example = test_queries[0]
    result = xiezhi.predict(example)
    print(f"输入: {example}")
    print(f"结果: {result}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    # 测试数据
    test_queries = [
        "我想买份终身寿险",
        "定期寿险和终身寿险哪个好？",
        "请推荐一款适合年轻人的寿险",
        "想给父母买份寿险保障一下",
        "我打算买份寿险，怎么买最划算？",
        "寿险保额一般选多少合适？",
        "寿险理赔流程复杂吗？",
        "被保险人去世后多久能赔？",
        "重疾险怎么买最划算？",
        "医疗险和百万医疗险有区别吗？",
        "车险怎么买最省钱？",
        "今天天气不错",
        "你是谁？",
        "我想买保险",
    ]
    
    model_path = r"D:/CodeSpaces/cangjie-ai/xiezhi/onnx_model"
    
    print("\n🚀 ONNX 推理性能测试\n")
    benchmark(model_path, test_queries, num_runs=100)

