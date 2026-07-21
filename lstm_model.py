import torch
import torch.nn as nn

class DrowningLSTM(nn.Module):
    def __init__(self, input_size=4, hidden_size=64, num_layers=2, num_classes=1):
        """
        LSTM for analyzing bounding box coordinates over time.
        Args:
            input_size: Number of features per timestep (e.g., [x1, y1, x2, y2] or [center_x, center_y, width, height]).
            hidden_size: Hidden dimension size for the LSTM.
            num_layers: Number of LSTM layers.
            num_classes: 1 for binary classification (Drowning vs Non-Drowning).
        """
        super(DrowningLSTM, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, num_classes)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        """
        x: Input tensor of shape (batch_size, sequence_length, input_size)
        """
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        
        out, _ = self.lstm(x, (h0, c0))
        out = out[:, -1, :] 
        
        out = self.fc(out)
        out = self.sigmoid(out)
        
        return out

class BehaviorAnalyzer:
    def __init__(self, sequence_length=30, input_size=4, threshold=0.8):
        self.sequence_length = sequence_length
        self.model = DrowningLSTM(input_size=input_size)
        self.threshold = threshold
        # self.model.load_state_dict(torch.load("lstm_weights.pth"))
        self.model.eval()
        
    def analyze_sequence(self, track_history):
        """
        Analyze a sequence of bounding box histories.
        track_history should be a list of lists: [[x, y, w, h], ...] 
        """
        if len(track_history) < self.sequence_length:
            return False, 0.0
            
        recent_history = track_history[-self.sequence_length:]
        input_tensor = torch.tensor([recent_history], dtype=torch.float32)
        
        with torch.no_grad():
            output = self.model(input_tensor)
            probability = output.item()
            
        return probability >= self.threshold, probability
