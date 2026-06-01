-- Bước 1: Thêm các cột mới vào bảng 'pricing'
ALTER TABLE pricing ADD RegionID NVARCHAR(50);
ALTER TABLE pricing ADD ProductID NVARCHAR(50);
ALTER TABLE pricing ADD PricingID NVARCHAR(50);
ALTER TABLE pricing ADD ProviderID NVARCHAR(50);
ALTER TABLE pricing ADD vmID NVARCHAR(50);

-- Bước 2: Cập nhật các cột với ID có tiền tố, tuần tự
WITH RankedData AS (
    -- Sử dụng ROW_NUMBER() để gán số thứ tự cho mỗi dòng
    -- ORDER BY (SELECT NULL) được dùng để tạo số thứ tự mà không cần một cột sắp xếp cụ thể
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS RowNum
    FROM pricing
)
UPDATE RankedData
SET
    RegionID = 'RE' + CAST(RowNum AS NVARCHAR(MAX)), -- Ví dụ: RE1, RE2, ...
    ProductID = 'PT' + CAST(RowNum AS NVARCHAR(MAX)), -- Ví dụ: PT1, PT2, ...
    PricingID = 'PC' + CAST(RowNum AS NVARCHAR(MAX)), -- Ví dụ: PC1, PC2, ...
    ProviderID = 'PR' + CAST(RowNum AS NVARCHAR(MAX)), -- Ví dụ: PR1, PR2, ...
    vmID = 'VM' + CAST(RowNum AS NVARCHAR(MAX));       -- Ví dụ: VM1, VM2, ...