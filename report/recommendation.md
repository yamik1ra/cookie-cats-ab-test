# Báo cáo đề xuất: Tối ưu vị trí cổng tiến trình (Gate) trong Cookie Cats

## 1. Câu hỏi kinh doanh
Việc dời cổng tiến trình (gate) đầu tiên từ màn 30 (`gate_30`, nhóm đối chứng) sang màn 40 (`gate_40`, nhóm thử nghiệm) có giúp cải thiện tỷ lệ giữ chân người chơi (Day 1 và Day 7 retention) cũng như mức độ tham gia (số ván chơi trong 14 ngày đầu) hay không?

## 2. Phương pháp
- **Kiểm tra chất lượng dữ liệu (`n = 90.189`):** Không có giá trị thiếu hay trùng lặp `userid`; giữ nguyên 3.994 người chơi 0 ván để phản ánh đúng hành vi sau cài đặt. Kiểm tra Sample Ratio Mismatch (SRM) bằng Chi-square so với tỷ lệ 50/50. Kiểm tra độ nhạy bằng cách chạy song song dữ liệu đầy đủ và dữ liệu loại bỏ 1 ngoại lai cực đoan (`sum_gamerounds = 49.854` ở `gate_30`).
- **Kiểm định A/B:** Dùng two-proportion z-test (hai phía), khoảng tin cậy 95% (Wilson/Newcombe) và bootstrap 10.000 lần (`seed = 42`) cho `retention_1` và `retention_7`. Dùng Mann-Whitney U cho phân phối `sum_gamerounds` do dữ liệu lệch phải mạnh.

## 3. Kết quả chính
- **Kiểm tra SRM:** `gate_30` có 44.700 người chơi (49,56%), `gate_40` có 45.489 người chơi (50,44%), Chi-square = 6,9024, `p = 0,0086` (< 0,05). Có dấu hiệu SRM nhẹ, cần lưu ý khi diễn giải.
- **Retention D1:** `gate_30` đạt **44,82%** (95% CI: 44,36%–45,28%) so với `gate_40` đạt **44,23%** (95% CI: 43,77%–44,69%). Chênh lệch -0,59 điểm % (`p = 0,0744`) chưa đạt ý nghĩa thống kê ở mức 5%, dù xác suất bootstrap `gate_30 > gate_40` là 96,32%.
- **Retention D7:** `gate_30` đạt **19,02%** (95% CI: 18,66%–19,39%) cao hơn có ý nghĩa thống kê so với `gate_40` đạt **18,20%** (95% CI: 17,85%–18,56%). Chênh lệch -0,82 điểm % (tương đương giảm 4,31% tương đối; 95% CI Newcombe: [-1,33; -0,31] điểm %; `p = 0,0016`), xác suất bootstrap `gate_30 > gate_40` đạt **99,97%**. Khi loại ngoại lai `49.854`, kết quả gần như không đổi (`p = 0,0016`).
- **Mức độ tham gia:** Trung vị số ván ở `gate_30` là **17** so với `gate_40` là **16** (Mann-Whitney U `p = 0,0502`). Tỷ lệ đạt từ 30 ván ở `gate_30` là 37,26% (so với 36,52% ở `gate_40`), đạt từ 40 ván là 30,35% (so với 30,40%). Lưu ý: `sum_gamerounds` chịu ảnh hưởng trực tiếp của vị trí cổng và không đồng nghĩa với số màn đã qua.

## 4. Đề xuất
**Giữ nguyên cổng ở màn 30 (`gate_30`), không triển khai `gate_40`.** Cổng ở màn 30 tạo điểm dừng tự nhiên sớm hơn, giúp hạn chế tình trạng người chơi quá tải/chán sớm (hedonic adaptation) và bảo toàn tỷ lệ giữ chân D7 cao hơn 0,82 điểm % — yếu tố cốt lõi cho cả doanh thu quảng cáo (IAA) lẫn mua hàng trong ứng dụng (IAP).

## 5. Rủi ro và giới hạn
1. **SRM (`p = 0,0086`):** Tỷ lệ chia nhóm lệch nhẹ khỏi 50/50 có thể do lỗi phân bổ ngẫu nhiên hoặc ghi nhận log; cần kiểm tra lại hệ thống bucketing trước khi triển khai các test sau.
2. **Thiếu dữ liệu doanh thu thực:** Dataset không có lượt xem quảng cáo, doanh thu IAP hay thời gian chơi, nên chưa đo trực tiếp tác động lên ARPDAU/LTV.

## 6. Test tiếp theo
1. Kiểm tra lại pipeline phân bổ A/B để loại bỏ SRM, sau đó thử nghiệm **vị trí cổng sớm hơn (màn 20 hoặc 25) so với màn 30** hoặc kết hợp **rewarded video / gói ưu đãi vượt cổng** tại màn 30 để đo trực tiếp cả Retention D7 và ARPDAU.
