# Truy xuất nguồn gốc nông sản bằng Blockchain + ABM

Quy trình: Thu hoạch -> Sơ chế -> Vận chuyển -> Nhận hàng. Lô mẫu: LO001.

## Cấu trúc
| Thư mục / file | Vai trò |
|---|---|
| contracts/Traceability.sol | Smart contract (phân quyền, thứ tự khâu, hash nối mốc, verifyCopy) |
| test/Traceability.test.js | 6 ca test tự động (4 cảnh + thứ tự + phân quyền) |
| scripts/demo.js | Demo 4 cảnh trong terminal |
| scripts/deploy-local.js | Triển khai lên mạng cục bộ + cấp quyền sẵn (dùng cho web) |
| scripts/deploy.js | Chỉ triển khai contract lên Sepolia |
| scripts/sepolia-demo.js | Triển khai Sepolia + chạy đủ 4 cảnh với 4 ví riêng |
| web-demo/index.html | Giao diện web nối với mạng cục bộ |
| abm/traceability_abm.py | Mô hình đa tác tử (Mesa) + 3 thí nghiệm |
| docs/abm_results.png | Biểu đồ kết quả ABM |

## Chạy phần blockchain (cần Node.js LTS)
    npm install
    npx hardhat compile
    npx hardhat test
    npx hardhat run scripts/demo.js

## Chạy trên mạng cục bộ + giao diện web
    Terminal 1:  npx hardhat node
    Terminal 2:  npx hardhat run scripts/deploy-local.js --network localhost
    Mở web-demo/index.html bằng Chrome, dán địa chỉ contract, bấm Kết nối.
    (Hoặc chạy demo terminal:  npx hardhat run scripts/demo.js --network localhost)

## Chạy ABM (cần Python 3.10+)
    cd abm
    pip install -r requirements.txt
    python traceability_abm.py

## Deploy Sepolia (tuỳ chọn)
    Copy .env.example thành .env, điền RPC và private key của ví thử nghiệm.
    npx hardhat run scripts/sepolia-demo.js --network sepolia   (deploy + chạy 4 cảnh)
    Hoặc chỉ deploy:  npx hardhat run scripts/deploy.js --network sepolia
    Ví deployer cần >= 0.05 Sepolia ETH (lấy từ faucet). Kết quả có link Etherscan.
