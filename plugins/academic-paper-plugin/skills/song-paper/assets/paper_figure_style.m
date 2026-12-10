function style = paper_figure_style()
% 实验图共用的起始色板，可按期刊字体和栏宽调整。
style.font = 'Arial';
style.ink = [28, 39, 50] / 255;
style.muted = [96, 111, 125] / 255;
style.rule = [207, 218, 226] / 255;
style.blue = [46, 85, 119] / 255;
style.teal = [48, 116, 114] / 255;
style.warm = [156, 98, 51] / 255;
style.red = [148, 76, 76] / 255;

% 深浅单调的灰绿色用于比较同一量级的数值。
anchors = [249, 250, 248; 226, 235, 231; 193, 215, 207; ...
    146, 181, 170; 95, 143, 132; 57, 106, 97; 27, 66, 62] / 255;
style.sequential = interp1(linspace(0, 1, size(anchors, 1)), ...
    anchors, linspace(0, 1, 256));
end
