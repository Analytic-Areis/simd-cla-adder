`timescale 1ns / 1ps

// Minimal 8x8 bitmap font ROM for the HDMI text dashboard and waveform labels.
// Supports '0'-'9', 'A'-'Z', and punctuation: ' ', '-', '_', ':', '=', '/', '(', ')', '[', ']', ','.
// row[2:0] selects scanline 0 (top) to 7 (bottom); col 0 is MSB (bit 7) on the left.
module font_rom (
    input  wire [7:0] char_code,
    input  wire [2:0] row,
    output reg  [7:0] pixels
);

    always @(*) begin
        case (char_code)
            " ": pixels = 8'b00000000;
            "-": begin
                case (row)
                    3'd3: pixels = 8'b01111110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "_": begin
                case (row)
                    3'd7: pixels = 8'b11111111;
                    default: pixels = 8'b00000000;
                endcase
            end
            ":": begin
                case (row)
                    3'd2, 3'd5: pixels = 8'b00011000;
                    default:    pixels = 8'b00000000;
                endcase
            end
            "=": begin
                case (row)
                    3'd2, 3'd4: pixels = 8'b01111110;
                    default:    pixels = 8'b00000000;
                endcase
            end
            "/": begin
                case (row)
                    3'd0: pixels = 8'b00000010;
                    3'd1: pixels = 8'b00000100;
                    3'd2: pixels = 8'b00001000;
                    3'd3: pixels = 8'b00010000;
                    3'd4: pixels = 8'b00100000;
                    3'd5: pixels = 8'b01000000;
                    3'd6: pixels = 8'b10000000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "(": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00001100;
                    3'd1, 3'd5: pixels = 8'b00011000;
                    3'd2, 3'd3, 3'd4: pixels = 8'b00110000;
                    default: pixels = 8'b00000000;
                endcase
            end
            ")": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00110000;
                    3'd1, 3'd5: pixels = 8'b00011000;
                    3'd2, 3'd3, 3'd4: pixels = 8'b00001100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "[": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b00110000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "]": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b00001100;
                    default: pixels = 8'b00000000;
                endcase
            end
            ",": begin
                case (row)
                    3'd5, 3'd6: pixels = 8'b00011000;
                    3'd7: pixels = 8'b00110000;
                    default: pixels = 8'b00000000;
                endcase
            end
            // Digits 0-9
            "0": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b01101110;
                    3'd3: pixels = 8'b01110110;
                    3'd4: pixels = 8'b01100110;
                    3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "1": begin
                case (row)
                    3'd0: pixels = 8'b00011000;
                    3'd1: pixels = 8'b00111000;
                    3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b00011000;
                    3'd6: pixels = 8'b01111110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "2": begin
                case (row)
                    3'd0: pixels = 8'b00111100;
                    3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b00000110;
                    3'd3: pixels = 8'b00011100;
                    3'd4: pixels = 8'b00110000;
                    3'd5: pixels = 8'b01100000;
                    3'd6: pixels = 8'b01111110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "3": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd5: pixels = 8'b01100110;
                    3'd2, 3'd4: pixels = 8'b00000110;
                    3'd3: pixels = 8'b00011100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "4": begin
                case (row)
                    3'd0: pixels = 8'b00001100;
                    3'd1: pixels = 8'b00011100;
                    3'd2: pixels = 8'b00111100;
                    3'd3: pixels = 8'b01101100;
                    3'd4: pixels = 8'b01111110;
                    3'd5, 3'd6: pixels = 8'b00001100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "5": begin
                case (row)
                    3'd0: pixels = 8'b01111110;
                    3'd1: pixels = 8'b01100000;
                    3'd2: pixels = 8'b01111100;
                    3'd3, 3'd4: pixels = 8'b00000110;
                    3'd5: pixels = 8'b01100110;
                    3'd6: pixels = 8'b00111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "6": begin
                case (row)
                    3'd0: pixels = 8'b00111100;
                    3'd1: pixels = 8'b01100000;
                    3'd2: pixels = 8'b01111100;
                    3'd3, 3'd4, 3'd5: pixels = 8'b01100110;
                    3'd6: pixels = 8'b00111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "7": begin
                case (row)
                    3'd0: pixels = 8'b01111110;
                    3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b00000110;
                    3'd3: pixels = 8'b00001100;
                    3'd4, 3'd5, 3'd6: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "8": begin
                case (row)
                    3'd0, 3'd3, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd4, 3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "9": begin
                case (row)
                    3'd0: pixels = 8'b00111100;
                    3'd1, 3'd2: pixels = 8'b01100110;
                    3'd3: pixels = 8'b00111110;
                    3'd4: pixels = 8'b00000110;
                    3'd5: pixels = 8'b01100110;
                    3'd6: pixels = 8'b00111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            // Uppercase A-Z
            "A": begin
                case (row)
                    3'd0: pixels = 8'b00011000;
                    3'd1: pixels = 8'b00111100;
                    3'd2: pixels = 8'b01100110;
                    3'd3: pixels = 8'b01111110;
                    3'd4, 3'd5, 3'd6: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "B": begin
                case (row)
                    3'd0, 3'd3, 3'd6: pixels = 8'b01111100;
                    3'd1, 3'd2, 3'd4, 3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "C": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd5: pixels = 8'b01100110;
                    3'd2, 3'd3, 3'd4: pixels = 8'b01100000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "D": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b01111000;
                    3'd1, 3'd5: pixels = 8'b01101100;
                    3'd2, 3'd3, 3'd4: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "E": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b01111110;
                    3'd1, 3'd2, 3'd4, 3'd5: pixels = 8'b01100000;
                    3'd3: pixels = 8'b01111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "F": begin
                case (row)
                    3'd0: pixels = 8'b01111110;
                    3'd1, 3'd2, 3'd4, 3'd5, 3'd6: pixels = 8'b01100000;
                    3'd3: pixels = 8'b01111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "G": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b01100000;
                    3'd3: pixels = 8'b01101110;
                    3'd4, 3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "H": begin
                case (row)
                    3'd0, 3'd1, 3'd2, 3'd4, 3'd5, 3'd6: pixels = 8'b01100110;
                    3'd3: pixels = 8'b01111110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "I": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "J": begin
                case (row)
                    3'd0, 3'd1, 3'd2, 3'd3: pixels = 8'b00001100;
                    3'd4, 3'd5: pixels = 8'b01101100;
                    3'd6: pixels = 8'b00111000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "K": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b01100110;
                    3'd1, 3'd5: pixels = 8'b01101100;
                    3'd2, 3'd4: pixels = 8'b01111000;
                    3'd3: pixels = 8'b01110000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "L": begin
                case (row)
                    3'd0, 3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b01100000;
                    3'd6: pixels = 8'b01111110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "M": begin
                case (row)
                    3'd0: pixels = 8'b01100011;
                    3'd1: pixels = 8'b01110111;
                    3'd2: pixels = 8'b01111111;
                    3'd3: pixels = 8'b01101011;
                    3'd4, 3'd5, 3'd6: pixels = 8'b01100011;
                    default: pixels = 8'b00000000;
                endcase
            end
            "N": begin
                case (row)
                    3'd0, 3'd5, 3'd6: pixels = 8'b01100110;
                    3'd1: pixels = 8'b01110110;
                    3'd2: pixels = 8'b01111110;
                    3'd3: pixels = 8'b01101110;
                    3'd4: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "O": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "P": begin
                case (row)
                    3'd0, 3'd3: pixels = 8'b01111100;
                    3'd1, 3'd2: pixels = 8'b01100110;
                    3'd4, 3'd5, 3'd6: pixels = 8'b01100000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "Q": begin
                case (row)
                    3'd0: pixels = 8'b00111100;
                    3'd1, 3'd2, 3'd3: pixels = 8'b01100110;
                    3'd4: pixels = 8'b01101110;
                    3'd5: pixels = 8'b01100100;
                    3'd6: pixels = 8'b00111010;
                    default: pixels = 8'b00000000;
                endcase
            end
            "R": begin
                case (row)
                    3'd0, 3'd3: pixels = 8'b01111100;
                    3'd1, 3'd2, 3'd6: pixels = 8'b01100110;
                    3'd4: pixels = 8'b01111000;
                    3'd5: pixels = 8'b01101100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "S": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b00111100;
                    3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b01100000;
                    3'd3: pixels = 8'b00111100;
                    3'd4: pixels = 8'b00000110;
                    3'd5: pixels = 8'b01100110;
                    default: pixels = 8'b00000000;
                endcase
            end
            "T": begin
                case (row)
                    3'd0: pixels = 8'b01111110;
                    3'd1, 3'd2, 3'd3, 3'd4, 3'd5, 3'd6: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "U": begin
                case (row)
                    3'd0, 3'd1, 3'd2, 3'd3, 3'd4, 3'd5: pixels = 8'b01100110;
                    3'd6: pixels = 8'b00111100;
                    default: pixels = 8'b00000000;
                endcase
            end
            "V": begin
                case (row)
                    3'd0, 3'd1, 3'd2, 3'd3: pixels = 8'b01100110;
                    3'd4: pixels = 8'b01100110;
                    3'd5: pixels = 8'b00111100;
                    3'd6: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "W": begin
                case (row)
                    3'd0, 3'd1, 3'd2: pixels = 8'b01100011;
                    3'd3: pixels = 8'b01101011;
                    3'd4: pixels = 8'b01111111;
                    3'd5: pixels = 8'b01110111;
                    3'd6: pixels = 8'b01100011;
                    default: pixels = 8'b00000000;
                endcase
            end
            "X": begin
                case (row)
                    3'd0, 3'd1, 3'd5, 3'd6: pixels = 8'b01100110;
                    3'd2, 3'd4: pixels = 8'b00111100;
                    3'd3: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "Y": begin
                case (row)
                    3'd0, 3'd1: pixels = 8'b01100110;
                    3'd2: pixels = 8'b00111100;
                    3'd3, 3'd4, 3'd5, 3'd6: pixels = 8'b00011000;
                    default: pixels = 8'b00000000;
                endcase
            end
            "Z": begin
                case (row)
                    3'd0, 3'd6: pixels = 8'b01111110;
                    3'd1: pixels = 8'b00000110;
                    3'd2: pixels = 8'b00001100;
                    3'd3: pixels = 8'b00011000;
                    3'd4: pixels = 8'b00110000;
                    3'd5: pixels = 8'b01100000;
                    default: pixels = 8'b00000000;
                endcase
            end
            default: pixels = 8'b00000000;
        endcase
    end

endmodule
