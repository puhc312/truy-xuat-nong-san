// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Truy xuất nguồn gốc nông sản: Thu hoạch -> Sơ chế -> Vận chuyển -> Nhận hàng
contract Traceability {
    struct Milestone {
        uint8 stage;        // 0..3
        address actor;      // người xác nhận
        uint256 timestamp;  // thời gian
        bytes32 dataHash;   // hash dữ liệu mốc
        bytes32 prevHash;   // hash của mốc trước
        bytes32 hash;       // hash của mốc này
        string data;        // dữ liệu nhỏ lưu trên chuỗi
    }

    address public admin;
    mapping(address => bool) public hasRole;
    mapping(address => uint8) public stageOf;   // địa chỉ được ghi khâu nào
    mapping(address => bool) public isAuditor;  // cơ quan kiểm tra: chỉ đọc
    mapping(string => Milestone[]) private lots;

    event RoleGranted(address indexed account, uint8 stage);
    event AuditorAdded(address indexed account);
    event MilestoneRecorded(string lotId, uint8 stage, address actor, bytes32 hash);

    modifier onlyAdmin() { require(msg.sender == admin, "Chi admin"); _; }

    constructor() { admin = msg.sender; }

    function grantRole(address account, uint8 stage) external onlyAdmin {
        require(stage < 4, "Khau khong hop le");
        hasRole[account] = true;
        stageOf[account] = stage;
        emit RoleGranted(account, stage);
    }

    function addAuditor(address account) external onlyAdmin {
        isAuditor[account] = true;
        emit AuditorAdded(account);
    }

    function recordMilestone(string calldata lotId, uint8 stage, string calldata data) external {
        require(hasRole[msg.sender] && stageOf[msg.sender] == stage, "Sai quyen hoac sai khau");
        Milestone[] storage chain = lots[lotId];
        require(stage == chain.length, "Sai thu tu khau");

        bytes32 prev = chain.length == 0 ? bytes32(0) : chain[chain.length - 1].hash;
        bytes32 dHash = keccak256(bytes(data));
        bytes32 h = keccak256(abi.encodePacked(prev, dHash, msg.sender, block.timestamp, stage));

        chain.push(Milestone(stage, msg.sender, block.timestamp, dHash, prev, h, data));
        emit MilestoneRecorded(lotId, stage, msg.sender, h);
    }

    function getLot(string calldata lotId) external view returns (Milestone[] memory) {
        return lots[lotId];
    }

    function milestoneCount(string calldata lotId) external view returns (uint256) {
        return lots[lotId].length;
    }

    /// Kiểm tra bản sao ngoài chuỗi: so dữ liệu với bản ghi trên chuỗi
    function verifyCopy(string calldata lotId, uint8 stage, string calldata copyData)
        external view returns (bool)
    {
        require(stage < lots[lotId].length, "Chua co moc nay");
        return lots[lotId][stage].dataHash == keccak256(bytes(copyData));
    }
}
